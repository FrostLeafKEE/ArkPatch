from preflight import *
import time,sys
from events import progress
def statinfo(f):
    s=f.stat()
    return [s.st_size,s.st_mtime_ns,s.st_ino]
def verify(which='old'):
    meta=audit()
    result={'index':index_hash,'files':{}}
    started=last=time.monotonic()
    done=0
    total=sum((root/r['name']).stat().st_size for r in meta['files'])
    for row in sorted(meta['files'],key=lambda x:-(root/x['name']).stat().st_size):
        p=load(row);r=p[which];file=root/p['name'];before=statinfo(file)
        check(before[0]==r['size'],str(file)+' size mismatch')
        digest=hashlib.sha1()
        with open(file,'rb',buffering=0) as h:
            while block:=h.read(4*1024**2):
                digest.update(block)
                done+=len(block)
                now=time.monotonic()
                progress('校验旧版',file.name,done,total,done/max(.1,now-started))
                if now-last>25 or (done==1024**3 and last==started):
                    print('read',round(done/1024**3,2),'GiB',round(done/1024**2/(now-started),1),'MiB/s',flush=True)
                    last=now
        check(statinfo(file)==before,'changed while reading')
        check(digest.hexdigest()==r['sha'],'hash mismatch '+str(file))
        print('verified',which,file.name,flush=True)
        result['files'][row['name']]=before
    from offline_engine import statefile
    statefile(workspace/f'{which}-verified.json',result)
    print('all files verified, elapsed',round(time.monotonic()-started,1),flush=True)
if __name__=='__main__':verify(*sys.argv[1:])
