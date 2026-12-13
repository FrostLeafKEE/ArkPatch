"""Schedule nonoverlapping moves. Persist only a source overlapping its own
write, or a source on an actual dependency cycle. All other writes run in
reader-before-overwriter order. This is deterministic for restart."""
from bisect import bisect_right
from heapq import heapify, heappop, heappush
from preflight import check

def layout(p,back=False):
    start,end,steps=('target','old','reverse') if back else ('old','target','forward')
    old=p[start]['chunks'];new=p[end]['chunks']
    for blocks,size in [(old,p[start]['size']),(new,p[end]['size'])]:
        pos=0
        for x,n,d in blocks:
            check(pos==x and n>0 and len(d)==40,'chunk boundaries')
            pos+=n
        check(pos==size,'file size')
    source={off:(n,d) for off,n,d in old}
    byindex={i:x for i,x,flag in p[steps] if flag!=1}
    check(len(byindex)==sum(flag!=1 for i,x,flag in p[steps]),'duplicate writes')
    check(all(0<=i<len(new) for i in byindex),'chunk index')
    check(all(source.get(x)==(n,d) for i,(x,n,d) in enumerate(new) if i not in byindex),'unexpected untouched block')
    offsets=[c[0] for c in new]; N=len(new)
    before=[[] for _ in range(N)]
    after=[[] for _ in range(N)]
    precede=0;save=set()
    for i,x in byindex.items():
        if x<0:continue
        off,n,d=new[i]
        check(source.get(x)==(n,d),'source')
        precede+=1 if off>x else -1
        if abs(off-x)<n:
            save.add(i)
            continue
        j=bisect_right(offsets,x)-1
        while 0<=j<N and offsets[j]<x+n:
            if j in byindex:
                before[j].append(i)
                after[i].append(j)
            j+=1
    stride=-1 if precede>0 else 1
    order=[]
    waiting=[len(b) for b in before]
    ready=[i*stride for i in byindex if not waiting[i]]
    heapify(ready)
    released=bytearray(N)
    def release(i):
        if released[i]:return
        released[i]=1
        for j in after[i]:
            waiting[j]-=1
            if not waiting[j]:heappush(ready,j*stride)
    cursor=0
    while len(order)<len(byindex):
        if ready:
            i=heappop(ready)*stride
            order.append(i);release(i)
        else:
            while cursor<N and (cursor not in byindex or not waiting[cursor]):cursor+=1
            check(cursor<N,'cycle lookup')
            i=cursor;trace=set()
            while i not in trace:
                trace.add(i)
                i=next(j for j in before[i] if not released[j])
            save.add(i)
            release(i)
    # Recompute safe read ordering from intersections without using graph state.
    written=bytearray(N)
    for i in order:
        check(not written[i],'repeated target')
        written[i]=1
        x=byindex[i]
        if x<0 or i in save:continue
        j=bisect_right(offsets,x)-1
        while 0<=j<N and offsets[j]<x+new[i][1]:
            check(not written[j],'unsafe order')
            j+=1
    return new,byindex,order,sorted(save,key=byindex.__getitem__)
