"""Play whole matches against a small fake game, at the level the brain sees."""
import json, random, sys
import reader as r
from brain import Brain, Stop, SHOP, EXP, REFRESH, SELL, FIGHT
from units import UNITS, rows
CFG=json.load(open('config.json'))
POOL=[n for n in UNITS]
class Game:
    def __init__(s,seed):
        s.rng=random.Random(seed); s.stage=[(a,b) for a,m in ((1,6),(2,5),(3,5)) for b in range(1,m+1)]
        s.i=0; s.lv=3; s.exp=0; s.c=10; s.board={('on',0):'Welt'}; s.known=set(); s.screen='board'; s.roll(); s.sel=None; s.log=[]
        s.board[('bench',8)]='LETTER'
    def roll(s): s.shop=[s.rng.choice(POOL) for _ in r.SHOP_X]
    def off(s): return r.OFF_X[6 if s.lv<8 else 7 if s.lv<10 else 8]
    def pos(s): return [('on',i,x) for i,x in enumerate(r.ON_X)]+[('off',i,x) for i,x in enumerate(s.off())]+[('bench',i,x) for i,x in enumerate(r.BENCH_X)]
    def at(s,x,y):
        for row,i,px in s.pos():
            if abs(px-x)<.02 and abs(r.ROW_Y[row]-y)<.03: return row,i
    # what the brain reads
    lines=[('x',.5,.5,'x')]; has_item=True; orbs=[]; bag=[]; held={}; image=__import__("PIL.Image",fromlist=["x"]).new("RGB",(2560,1600))
    node=property(lambda s:s.stage[s.i]); coins=property(lambda s:s.c); level=property(lambda s:s.lv)
    exp_missing=property(lambda s:[0,0,2,6,10,16,24,48,60,72,999][s.lv]-s.exp)
    field=lambda s:sum(1 for k in s.board if k[0]!='bench')
    room=property(lambda s:s.field()<s.lv)
    cards=property(lambda s:[None if n is None else {'name':n,'x':x} for n,x in zip(s.shop,r.SHOP_X)])
    names=property(lambda s:{k:(v if v in s.known else None) for k,v in s.board.items()})
    filled=property(lambda s:{(row,i):{'x':x,'y':r.ROW_Y[row]} for row,i,x in s.pos() if (row,i) in s.board})
    empty=property(lambda s:[(row,i,x,r.ROW_Y[row]) for row,i,x in s.pos() if (row,i) not in s.board])
    detail=property(lambda s:{'name':s.board[s.sel]})
    def learn(s,slot,name): s.known.add(name)
    def add(s,n):
        for i in range(9):
            if ('bench',i) not in s.board: s.board['bench',i]=n; return True
    def do(s,a):
        x,y=a['x'],a['y']; assert 0<=x<=1 and 0<=y<=1
        near=lambda p:abs(p[0]-x)<.004 and abs(p[1]-y)<.004
        if s.screen=='board':
            if a['action']=='drag':
                f,t=s.at(x,y),s.at(a['x2'],a['y2'])
                if f is None: return  # equipment
                n=s.board.get(f); assert n and n!='LETTER'
                if t is None or t[0]!='bench' and t[0] not in rows(n): return
                if s.rng.random()<.1: return  # drags sometimes fail in the real game
                o=s.board.get(t)
                if o is None and s.field()>=s.lv: return
                del s.board[f]; s.board[t]=n
                if o: s.board[f]=o
            elif near(SHOP): s.screen='shop'
            elif near(FIGHT): s.screen='armor' if s.node in((1,4),(2,4)) and not getattr(s,'arm',0)==s.i else 'result'; s.arm=s.i
            else:
                k=s.at(x,y)
                if k in s.board:
                    if s.board[k]=='LETTER': del s.board[k]; s.screen='letter'
                    else: s.sel=k; s.screen='detail'
        elif s.screen=='shop':
            if near(SHOP): s.screen='board'
            elif near(EXP):
                assert s.c>=4; s.c-=4; s.exp+=4
                if s.exp>=[0,0,2,6,10,16,24,48,60,72,999][s.lv]: s.lv+=1; s.exp=0
            elif near(REFRESH): assert s.c>=2; s.c-=2; s.roll()
            else:
                j=[abs(x-q)<.01 for q in r.SHOP_X].index(True); n=s.shop[j]; assert n and s.c>=UNITS[n][0],'overspent'
                assert s.add(n),'bench full'; s.c-=UNITS[n][0]; s.shop[j]=None
        elif s.screen=='detail':
            if near(SELL): s.log.append(s.board[s.sel]); assert s.sel[0]=='bench'; s.c+=1; del s.board[s.sel]
            s.screen='board'
        elif s.screen=='letter': s.add('Acheron'); s.screen='board'
        elif s.screen=='armor':
            if y>.8: s.screen='board'
        elif s.screen=='result':
            s.i+=1; s.c+=12+(s.c//10 if 20<=s.c<30 else 3 if s.c>=30 else 0); s.roll(); s.screen='board'
            if s.i==len(s.stage): s.i-=1; s.screen='end_last'
        elif s.screen=='end_last': s.screen='main'
def play(seed):
    g=Game(seed); b=Brain(CFG); n=0; waits=0
    while True:
        n+=1; assert n<3000,'too many steps'
        try: acts=b.decide(g)
        except Stop as e: assert str(e)=='match finished',e; break
        waits=0 if acts else waits+1; assert waits<5,('stuck',g.screen)
        for a in acts: g.do(a)
    f=[v for k,v in g.board.items() if k[0]!='bench']; from collections import Counter
    c=Counter(x for u in set(f) for x in UNITS[u][1]); return n,g.lv,len(f),{k[:9]:c[k] for k in CFG['goals']},g.c,len(g.log)
for seed in range(30):
    out=play(seed)
    if seed<6: print(seed,*out)
import statistics as st
R=[play(x) for x in range(30)]
print('average level',st.mean(r[1] for r in R),'bonds',{k:st.mean(r[3][k] for r in R) for k in R[0][3]},'coins left',st.mean(r[4] for r in R))
import synergy
def last(seed):
    g=Game(seed); b=Brain(CFG)
    while True:
        try: acts=b.decide(g)
        except Stop: return {v for k,v in g.board.items() if k[0]!='bench' and v in UNITS}
        for a in acts: g.do(a)
T=[last(x) for x in range(30)]
print('final power',round(st.mean(synergy.power(t) for t in T),1),'wasted places',sum(len(synergy.idle(t)) for t in T),'outside the comp',round(st.mean(sum(not UNITS[n][1]&set(CFG['goals']) for n in t) for t in T),2))
print('30 matches finished')
