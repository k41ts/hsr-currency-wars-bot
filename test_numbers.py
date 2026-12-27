import reader
from pathlib import Path
F=Path('fixtures')
C=dict(n43=26,n45=30,n46=27,n48=29,n49=5,n52=17,n53=7,n59=8,n61=21,n62=1,n69=21,n72=24,n73=0,n81=18,n84=18,n88=32,n89=0,n94=13,n98=9,n106=21,n111=30,n113=27,q4=23,q5=16,n124=34,n125=31,n128=44,n130=41,q6=34,n131=3)
L=dict(n43=7,n53=8,n59=8,n61=8,n73=9,n84=9,n89=9,n98=10,n106=10,q4=10,n131=10,n46=7,n52=7)
bad=0
for name,table,f in(('coins',C,reader.coins),('level',L,reader.level)):
    for k,v in table.items():
        got=f(reader.load(F/f'{k}.jpg'))
        if got!=v: bad+=1; print(name,k,'want',v,'got',got)
print(len(C)+len(L)-bad,'/',len(C)+len(L))
