import reader as r
def faces():
    import bot
    F=bot.Faces(None)
    N={'on':['Kai',"Dan Heng Imbibitor Lunae",'Acheron','Sparkle'],'off':['Evernight','March 7th','Jade','Dan Heng Imbibitor Lunae',None,'Welt','The Dahlia','?Peppy'],'bench':['Huohuo','Sparkle','Welt',None,None,'Kai','Cipher',None,'Rappa']}
    for n in ('n105',):
        f,_=r.slots(r.load(f'fixtures/{n}.jpg'))
        for (row,i),u in f.items():
            if N[row][i]: F.add(u['art'],N[row][i])
    f,_=r.slots(r.load('fixtures/n85.jpg')); F.add(f['off',0]['art'],'Rappa')
    return F
