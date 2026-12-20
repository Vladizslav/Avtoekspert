from pathlib import Path
import sys,time,hashlib,zipfile,random,json
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]))
from vision import *
from PIL import ImageFile
start=time.time()
z=zipfile.ZipFile(w/'car.zip')
net=session('clip.onnx')
seen=set()
for i in ['train','val']:
 for p in (ROOT/'research/data'/i/'images').glob('*jpg'):seen.add(hashlib.sha256(p.read_bytes()).hexdigest())
out=[];xx=[]
for grp,size in [('training',920),('validation',230)]:
 lists=[]
 for c in ('00-damage','01-whole'):
    names=sorted([p for p in z.namelist() if '/'+grp+'/'+c+'/' in p and p.lower().endswith(('jpg','png','jpeg'))])
    random.Random(321).shuffle(names)
    lists.append(names[:size])
 for pair in zip(*lists):
  for s in pair:
    raw=z.read(s)
    h=hashlib.sha256(raw).hexdigest()
    if h in seen:continue
    try:
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
        vec=describe(im,net)
    except Exception as e:print('skip',s,str(e));continue
    pixel=hashlib.sha256(im.tobytes()).hexdigest()
    if pixel in seen:continue
    seen.add(pixel);seen.add(h)
    xx.append(vec);out.append((s,h,int('00-damage' in s)))
    if len(out)%50==0:
        print(len(out),time.time()-start,flush=True)
        np.savez(w/'gatefull.npz',x=xx,rows=out)
 np.savez(w/'gatefull.npz',x=xx,rows=out)
 print(grp,len(out),time.time()-start,flush=True)


