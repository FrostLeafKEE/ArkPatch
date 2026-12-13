"""Read just the public build ID and depot manifest numbers for app 2399830."""
import struct
from settings import steam
def versions(app_id=2399830):
    path=steam/'appcache'/'appinfo.vdf'
    def require(ok):
        if not ok:raise ValueError('Unexpected Steam app metadata layout')
    with path.open('rb') as f:
        magic,universe,lookup=struct.unpack('<IIQ',f.read(16))
        require(magic==0x07564429 and universe==1)
        while f.tell()<lookup:
            app=struct.unpack('<I',f.read(4))[0]
            if not app:raise ValueError('ARK app missing from local Steam version index')
            length=struct.unpack('<I',f.read(4))[0]
            require(length>60 and f.tell()+length<=lookup)
            if app!=app_id:
                f.seek(length,1)
                continue
            f.seek(60,1)
            block=f.read(length-60)
            break
        else:raise ValueError('No app data')
        f.seek(lookup)
        count=struct.unpack('<I',f.read(4))[0]
        keys=f.read().split(b'\0')
        require(count<=len(keys))
    cursor=0
    def cstring():
        nonlocal cursor
        end=block.index(0,cursor)
        v=block[cursor:end];cursor=end+1
        return v
    def walk(prefix):
        nonlocal cursor
        require(len(prefix)<64)
        while cursor<len(block):
            k=block[cursor];cursor+=1
            if k==8:return
            idx=struct.unpack_from('<I',block,cursor)[0];cursor+=4
            key=keys[idx].decode('utf8')
            names=prefix+(key,)
            if k==0:
                yield from walk(names)
                continue
            if k==1:value=cstring().decode('utf8','replace')
            elif k in (2,3,4,6,7,10):
                n=8 if k in (7,10) else 4
                value=str(int.from_bytes(block[cursor:cursor+n],'little'));cursor+=n
            else:raise ValueError('Unsupported VDF type '+str(k))
            if names[:2]==('appinfo','depots'):yield names[2:],value
    rows=dict(walk(()))
    build=rows[('branches','public','buildid')]
    gids={int(k[0]):v for k,v in rows.items() if len(k)==4 and k[0].isdigit() and k[1:]==('manifests','public','gid') and v.isdigit()}
    require(build.isdigit() and bool(gids))
    return build,gids
