"""Feed the recorded match in time order through one brain that starts knowing no faces."""
import glob, json, sys
import bot, reader
from brain import Brain, Stop
ps=[p for p in sorted(glob.glob('captures/*.jpg')) if '163140'<=p[9:15]<='171000']
part=sys.argv[1] if len(sys.argv)>1 else 'all'
if part=='a': ps=[p for p in ps if p[9:15]<'165000']
if part=='b': ps=[p for p in ps if p[9:15]>='165000']
b=Brain(json.load(open('config.json'))); F=bot.Faces(None); arts={}; wait=0; acted=0; nodes=[]
for p in ps:
    v=bot.View(reader.load(p),F); v.arts=arts
    try: a=b.decide(v)
    except Stop as e:
        assert str(e)=='match finished',(p,e); print('reached the menu:',e,p); break
    if v.screen in('unknown','battle'): assert not a; continue
    wait=0 if a else wait+1; assert wait<3,('stalled',p,v.screen)
    acted+=bool(a)
    if v.screen=='board': arts={s:u['art'] for s,u in v.filled.items()}
    if nodes[-1:]!=[b.node]: nodes.append(b.node)
print(part,len(ps),'frames',acted,'acted; rounds',nodes,'finished',b.finished,'faces',sorted(set(F.names)))
