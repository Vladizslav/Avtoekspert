"""Повторная проверка обеих версий в реальном конвейере. Запуск из Winter."""
import sys,csv
from pathlib import Path
c=Path(__file__).resolve().parent
sys.path.insert(0,str(c.parents[1]))
from vision import *
def read(f):return list(csv.DictReader((c/f).open(encoding='utf-8-sig'),delimiter=';'))
net=Vision();old=session('features.onnx');bank=dict(np.load(ROOT/'models/bank.npz'))
data=ROOT/'research/data'
for subset in ['val','control']:
    rows=[(data/'val/images'/(x['id']+'.jpg'),x) for x in read('labels.csv') if x['split']=='val'] if subset=='val' else [(data/'dataset'/x['filename'],x) for x in read('extra.csv') if x['group']=='control']
    scores=np.zeros((2,3),int)
    for file,r in rows:
        # Reproduce the original classification experiment before the presence filter.
        raw_im=ImageOps.exif_transpose(Image.open(file)).convert('RGB')
        whole=describe(raw_im,net.encoder)
        regions=segment(net.seg,raw_im)
        result=net.rank(whole,describe(crop(raw_im,regions),net.encoder) if regions else whole)
        im=Image.open(file).convert('RGB')
        prev=vote(features(old,im),bank)
        for j,k in enumerate(['part','kind']):
            scores[j]+=[str(prev[k][0])==r[k],result[k][0]==r[k],r[k] in result[k]]
    print(subset,len(rows),'part,kind | previous, new, top2',scores)

