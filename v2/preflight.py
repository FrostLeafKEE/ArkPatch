"""Read-only verification. This script does not change the game or start Steam."""
from pathlib import Path
import hashlib, json, os, re
from collections import defaultdict
from settings import root,acf,workspace,vault,cache,index_hash

def check(ok,label):
    if not ok: raise RuntimeError(label)
def audit():
    data=(vault/'index.json').read_bytes()
    check(hashlib.sha256(data).hexdigest()==index_hash,'index mismatch')
    m=json.loads(data)
    check(m['files'] and len({r['name'].lower() for r in m['files']})==len(m['files']),'无效的更新计划')
    check(all(re.fullmatch(r'plan-\d+\.json',r['filename']) for r in m['files']),'计划路径无效')
    return m
def load(row):
    raw=(vault/row['filename']).read_bytes()
    check(hashlib.sha256(raw).hexdigest()==row['digest'],'plan mismatch')
    p=json.loads(raw)
    check(p['name']==row['name'] and p['depot']==row['depot'],'mapping')
    relative=Path(row['name'])
    check(not relative.drive and not relative.root and not set(x.lower() for x in relative.parts).intersection({'..','saved','save backups','mods','localprofiles','savedarkslocal'}),'不允许写入此目录')
    file=root/row['name']
    check(file.resolve()==file and file.is_relative_to(root) and file.stat().st_nlink==1 and 'Saved' not in file.parts, 'path')
    return p
def unique(p,reverse=False):
    owner=p['depot']
    key='old' if reverse else 'target'
    for i,src,flag in p['reverse' if reverse else 'forward']:
        if src<0:
            off,size,sha=p[key]['chunks'][i]
            yield (vault/f'old-{owner}'/f'{sha}.bin' if reverse else cache/f'{owner}-{sha}.bin'), (size,sha)
def check_cache(rows):
    from events import progress
    needed,old={},{}
    for row in rows:
        p=load(row)
        needed.update(unique(p));old.update(unique(p,True))
    check(bool(rows),'empty plan')
    missing=0
    for group in old,needed:
        for ix,(file,(size,sha)) in enumerate(group.items()):
            if ix%16==0:progress('写入前复核',('旧版恢复块' if group is old else '新版补丁块')+f'   {ix:,} / {len(group):,}',ix,len(group))
            check(file.resolve()==file and not file.is_symlink(),'数据块路径异常')
            if group is needed and not file.is_file():
                missing+=1
                continue
            b=file.read_bytes()
            check(len(b)==size and hashlib.sha1(b).hexdigest()==sha, 'invalid block '+file.name)
        print('recovery' if group is old else 'update',len(group)-missing,'verified,',missing,'missing',flush=True)
    return not missing
if __name__=='__main__':
    import sys
    index=audit()
    sys.exit(0 if check_cache(index['files']) else 2)
