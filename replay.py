"""Run the real reader and brain over recorded frames. Nothing is clicked."""
import glob,json,collections,sys,concurrent.futures as cf
def setup():
    global B,F,bot,reader
    import bot,reader,test_seed; B=json.load(open('config.json')); F=test_seed.faces()
def one(p):
    from brain import Brain,Stop
    v=bot.View(reader.load(p),F); b=Brain(B); out=[]
    try:
        a=b.decide(v)
        if v.screen=='board':   # look past the orb sweep
            a=b.decide(v)
            for _ in range(12):            # unknown portraits would be inspected first
                if b.pending is None or b.sell: break
                b.pending=None; a=b.decide(v)
    except Stop as e: a='STOP '+str(e)
    info=''
    if v.screen=='shop': info=f"coins {v.coins} lv {v.level} "+','.join(c['name'] or '?' if c else '-' for c in v.cards)
    if v.screen=='board': info=f"{v.node} room {v.room} "+' '.join(f"{k[0]}{k[1]}={n}" for k,n in v.names.items() if n)
    return p,v.screen,a,info
if __name__=='__main__':
    ps=sorted(glob.glob('captures/1[67]*.jpg'))+sorted(glob.glob('fixtures/*.jpg'))
    with cf.ProcessPoolExecutor(6,initializer=setup) as e: R=list(e.map(one,ps,chunksize=6))
    json.dump(R,open('replay.json','w'))
    c=collections.defaultdict(collections.Counter)
    for p,s,a,i in R: c[s]['wait' if a==[] else 'stop' if isinstance(a,str) else a[0]['action']+str(len(a))]+=1
    for s in c: print(s,dict(c[s]))
