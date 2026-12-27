"""Build glyphs.npz from recorded frames whose numbers were read by eye."""
import glob, numpy as np, reader
COINS={163632:22,163818:13,164114:5,164604:27,164802:7,165135:17,165302:0,165734:13,165855:9,170218:16,170514:36,170437:44}
LEVELS={163632:5,164114:7,164802:8,165135:8,165302:9,165734:9,165855:10,170218:10}
cells,labels=[],[]
for table,box,lo,hi,c in ((COINS,reader.COIN_BOX,26,44,True),(LEVELS,reader.LEVEL_BOX,46,66,False)):
    for t,v in table.items():
        g=reader.glyphs(reader.load(glob.glob(f'captures/{t}_*')[0]),box,lo,hi,c)
        if len(g)!=len(str(v)): print('segmentation',t,v,len(g)); continue
        cells+=g; labels+=[int(x) for x in str(v)]
np.savez_compressed(reader.GLYPHS,cells=np.array(cells),labels=np.array(labels)); print(sorted(set(labels)),len(labels))
