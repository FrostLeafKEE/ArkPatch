"""Windows integration tests. All downloads, game files and saves are fixtures."""
from pathlib import Path
import os,sys,tempfile,io,contextlib,unittest
from unittest.mock import patch,Mock
import bridge as ui, offline_engine as eng, preflight as pf, steam_blocks as dl
import events, test_offline, project as pj, apply_start as app, steam_manifest as sm

class Tests(unittest.TestCase):
    def fixture(self,exercise):
        with tempfile.TemporaryDirectory(prefix='ark-v2-') as tmp,contextlib.redirect_stdout(io.StringIO()),contextlib.ExitStack() as stack:
            self.stack=stack
            self.path=Path(tmp).resolve()
            for module in (eng,pf,test_offline.vb,sm,dl):
                for key in ('root','workspace','vault','cache','acf','index_hash','quiet'):
                    if hasattr(module,key):stack.enter_context(patch.object(module,key,getattr(module,key)))
            stack.enter_context(patch.object(events,'home',self.path))
            stack.enter_context(patch.dict(os.environ,ARK_LOCAL_REQUEST='f'*32))
            stack.enter_context(patch.object(ui,'proc',return_value=True))
            stack.enter_context(patch.object(ui,'versions',return_value=('222',{})))
            stack.enter_context(patch.object(dl,'proc',return_value=True))
            stack.enter_context(patch.object(dl,'out',self.path/'steam-out'))
            stack.enter_context(patch.object(eng.subprocess,'Popen',side_effect=AssertionError('No external process in tests')))
            def setup(meta,arr,acf):
                for module in (ui.cfg,app,pj):
                    for k in ('workspace','vault','cache','acf','root','index_hash'):
                        if hasattr(module,k):
                            stack.enter_context(patch.object(module,k,getattr(eng,k)))
                stack.enter_context(patch.object(ui.cfg,'home',self.path))
                stack.enter_context(patch.object(ui.cfg,'settings',self.path/'active.json'))
                stack.enter_context(patch.object(ui,'HERE',self.path))
                ui.cfg.settings.write_text('{}')
                dl.out.mkdir()
                for p in [eng.root,eng.acf,eng.workspace,eng.vault,dl.out,eng.cache]:
                    self.assertTrue(p.resolve().is_relative_to(self.path))
                exercise(meta,arr,acf)
            test_offline.isolate(self.path,setup)

    def test_library_discovery(self):
        with tempfile.TemporaryDirectory(prefix='ark-library-') as tmp:
            folder = Path(tmp).resolve()
            client = folder / 'Steam'
            other = folder / 'Steam Library'
            for lib in (client, other):
                (lib / 'steamapps').mkdir(parents=True)
            self.assertIsNone(ui.cfg.find_game(client))
            paths = client / 'steamapps' / 'libraryfolders.vdf'
            escaped = str(other).replace('\\', '\\\\')
            paths.write_text(f'"libraryfolders"\n{{\n\t"path"\t"{escaped}"\n}}', encoding='utf-8')
            manifest = Path('steamapps') / 'appmanifest_2399830.acf'
            (other / manifest).touch()
            self.assertEqual(ui.cfg.find_game(client), other / 'steamapps' / 'common' / ui.cfg.GAME)
            (client / manifest).touch()
            self.assertIsNone(ui.cfg.find_game(client))

    def test_shared_volume(self):
        space = pj.required_volumes([
            (Path('D:/Games'), 10, 2), (Path('d:/Backups'), 30, 3),
            (Path('C:/Steam'), 0, 2), (Path('C:/Cache'), 60, 2)])
        self.assertEqual(space, {'D:\\': (40, 3), 'C:\\': (60, 2)})

    def test_states(self):
        r=dict(flags=4,build='111',target='111',result='0',latest='111',touched=False)
        mode=lambda:ui.classify(r)[0]
        self.assertEqual(mode(),'current')
        r['latest']=''
        self.assertEqual(mode(),'unknown')
        r.update(flags=550,latest='222',target='222')
        self.assertEqual(mode(),'available')
        self.assertEqual(ui.classify(r,True,False)[0],'continue')
        r['touched']=True
        self.assertEqual(mode(),'waiting')
        r.update(flags=4,build='222')
        self.assertEqual(ui.classify(r,True,True)[0],'resume')
        with self.assertRaisesRegex(RuntimeError,'Added or removed'):
            list(sm.changes({'test':{}},{},1))

    def test_confirmation_must_match_plan(self):
        def run(meta,arr,original):
            result={'write':1234,'space':{'cache':120,'backup':240,'game':42}}
            with patch.object(ui,'require_safe'),patch.object(ui,'status',return_value={'job':'111-222','mode':'available','download':33}),patch.object(ui,'parts',return_value=meta),patch.object(ui,'preview',return_value=result),patch.object(ui,'emit') as out,patch.object(ui,'prepare') as prepare:
                ui.execute('plan','111-222')
                receipt=out.call_args.kwargs['approval']
                self.assertEqual(receipt,ui.plan_id(meta,result))
                result['space']['backup']+=1
                with self.assertRaisesRegex(RuntimeError,'重新计算'):ui.execute('apply','111-222',receipt)
                prepare.assert_not_called()
                self.assertEqual(eng.acf.read_bytes(),original)
        self.fixture(run)

    def test_corrupt_refused_before_write(self):
        def run(meta,arr,original):
            file=next(eng.cache.glob('*.bin'))
            file.write_bytes(b'x'*file.stat().st_size)
            with self.assertRaisesRegex(RuntimeError,'invalid block'):eng.run()
            self.assertEqual(eng.acf.read_bytes(),original)
            self.assertFalse((eng.vault/'write'/'transaction.json').exists())
            for f,(a,b) in arr.items():self.assertEqual((eng.root/f).read_bytes(),b''.join(a))
        self.fixture(run)

    def test_pause_resume_and_commit_gap(self):
        def run(meta,arr,original):
            marker=eng.vault/'write'/'complete.json'
            real=eng.patch_one
            def pause(*args,**kw):
                def hook(i):
                    if i==1:events.pause_path().touch()
                kw['hook']=hook
                real(*args,**kw)
            with patch.object(eng,'patch_one',pause), self.assertRaises(events.Paused):eng.run()
            self.assertFalse(marker.exists())
            self.assertEqual(ui.status()['mode'],'resume')
            self.assertEqual(eng.acf.read_bytes(),original)
            events.pause_path().unlink()
            save=eng.statefile
            def cut(path,payload):
                if path==marker:raise InterruptedError('simulated power loss')
                save(path,payload)
            with patch.object(eng,'statefile',cut), self.assertRaises(InterruptedError):eng.run()
            self.assertFalse(marker.exists())
            self.assertIn('"buildid"\t"222"',eng.acf.read_text())
            self.assertEqual(ui.status()['mode'],'resume')
            with patch.object(eng,'patch_one',side_effect=AssertionError('Must not rewrite')):
                app.start()
            self.assertEqual(ui.status()['mode'],'current')
            self.assertTrue(marker.is_file())
            for f,(a,b) in arr.items():self.assertEqual((eng.root/f).read_bytes(),b''.join(b))
            (eng.root/next(iter(arr))).write_bytes(b'changed')
            self.assertEqual(ui.status()['mode'],'changed')
        self.fixture(run)

    def test_cache_guard(self):
        def run(meta,arr,original):
            with self.assertRaises(RuntimeError):ui.execute('clean','222')
            eng.run()
            with self.assertRaisesRegex(RuntimeError,'版本已变化'):ui.execute('clean','111')
            files=list(eng.cache.glob('*.bin'))
            other=eng.cache/('2399831-'+'f'*40+'.bin');other.write_bytes(b'unrelated')
            selected=files[0];original=selected.read_bytes()
            selected.write_bytes(b'x'*len(original))
            with self.assertRaisesRegex(RuntimeError,'缓存内容变化'):ui.execute('clean','222')
            self.assertTrue(all(f.is_file() for f in files))
            selected.write_bytes(original)
            self.assertEqual(len(ui.cache_files()),len(files))
            ui.execute('clean','222')
            self.assertFalse(any(f.exists() for f in files))
            self.assertEqual(other.read_bytes(),b'unrelated')
            self.assertTrue(list(eng.vault.rglob('*.bin')))
            self.assertTrue((eng.vault/'write'/'complete.json').exists())
        self.fixture(run)

    def test_reuse_and_network_retry(self):
        def run(meta,arr,original):
            files=list(eng.cache.glob('*.bin'));self.assertGreater(len(files),2)
            payload={f.stem.split('-')[1]:f.read_bytes() for f in files}
            a,b=files[:2]
            a.unlink();b.write_bytes(b'broken')
            clock=Mock();clock.monotonic.side_effect=iter(range(0,1000000,25))
            requests=[]
            def send(args,**kw):
                self.assertEqual(args[1:5],['-ifrunning','-silent','-url','steam://'])
                self.assertTrue(kw['startupinfo'].dwFlags & dl.subprocess.STARTF_USESHOWWINDOW)
                self.assertEqual(kw['startupinfo'].wShowWindow,dl.subprocess.SW_HIDE)
                for i in range(5,len(args),4):
                    cmd,game,dep,h=args[i:i+4]
                    self.assertEqual((cmd,game),('+download_chunk','2399830'))
                    requests.append(h)
                    data=b'error' if len(requests)==1 else payload[h]
                    (dl.out/f'2399830_{dep}_{h}.chunk').write_bytes(data)
            with patch.object(dl.subprocess,'run',side_effect=send),patch.object(dl,'time',clock):
                dl.main()
                self.assertEqual(len(requests),3)
                self.assertEqual(set(requests),{a.stem.split('-')[1],b.stem.split('-')[1]})
                dl.main()
                self.assertEqual(len(requests),3)
            self.assertEqual(eng.acf.read_bytes(),original)
            self.assertTrue(pf.check_cache(meta['files']))
        self.fixture(run)

    def test_save_snapshot(self):
        def run(meta,arr,original):
            saved=eng.root/'ShooterGame'/'Saved'
            for sub in ('Config','SavedArksLocal','SaveGames','LocalProfiles','Logs'):
                f=saved/sub/'test.data'
                f.parent.mkdir(parents=True);f.write_bytes(b'example')
            dest=self.path/'saves'
            pj.snap_saves(dest)
            entries=eng.state(dest/'saves-sha256.json',{})
            self.assertEqual(len(entries),4)
            for rel,h in entries.items():
                self.assertEqual(ui.hashfile(dest/rel),h)
                self.assertEqual(ui.hashfile(eng.root/rel),h)
        self.fixture(run)

if __name__=='__main__':unittest.main(verbosity=2)
