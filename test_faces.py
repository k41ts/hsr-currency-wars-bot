import reader as r
L={'n44':'TB aa W bb|Rappa March Cipher','n54':'TB aa W Sparkle|Rappa March Cipher','n70':'TB DH W Sparkle|Rappa March Cipher DHoff aa',
 'n85':'TB DH Acheron Sparkle|Rappa March Cipher DHoff aa W','n78':'TB DH Acheron Sparkle|Rappa March Cipher DHoff aa W',
 'n105':'TB DH Acheron Sparkle|Evernight March Jade DHoff aa W Dahlia Peppy'}
A=[]
for n,t in L.items():
    f,e=r.slots(r.load(f'fixtures/{n}.jpg')); on,off=t.split('|')
    for row,names in(('on',on.split()),('off',off.split())):
        for i,k in enumerate(names): A.append((k,f[row,i]['art'],n,row))
f,e=r.slots(r.load('fixtures/n105.jpg'))
for i,k in enumerate(['Huohuo','Sparkle','W',None,'DH?','TB','Cipher',None,'Rappa']):
    if k and k!='DH?': A.append((k,f['bench',i]['art'],'n105','bench'))
same=[(r.similar(a[1],b[1]),a[0],a[2:],b[2:]) for i,a in enumerate(A) for b in A[:i] if a[0]==b[0]]
diff=[(r.similar(a[1],b[1]),a[0],b[0]) for i,a in enumerate(A) for b in A[:i] if a[0]!=b[0]]
print(len(same),'same, lowest',sorted(same)[:8]); print(len(diff),'different, highest',sorted(diff)[-4:])
d2=sorted(x for x in diff if not {x[1],x[2]}<={'DH','DHoff'})[-4:]; print('different people, highest',d2)
assert d2[-1][0]<0.82
