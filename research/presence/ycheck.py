from pathlib import Path
import sys,time,zipfile,json
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]))
from vision import *
z=zipfile.ZipFile(w/'car.zip');net=session('damage.onnx')
results={}
for n in z.namelist():
 if 'validation/' not in n:continue
 try:
  im=ImageOps.exif_transpose(Image.open(io.BytesIO(z.read(n)))).convert('RGB')
  masks=segment(net,im)
  results[n]=[(x['conf'],x['area']) for x in masks]
 except Exception as e:print(n,str(e))
 if len(results)%50==0: print(len(results),flush=True)
(w/'testmasks.json').write_text(json.dumps(results))

