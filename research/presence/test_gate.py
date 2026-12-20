from pathlib import Path
import sys,zipfile,json,csv,collections,io,base64
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]))
from vision import *
v=Vision()
z=zipfile.ZipFile(w/'car.zip')
m=json.loads((w/'testmasks.json').read_text())
stats=collections.Counter()
allrows=[]
for r in csv.DictReader((w/'presence.csv').open(encoding='utf-8-sig'),delimiter=';'):
   n=r['path'];y=int(r['label'])
   raw=z.read(n)
   pred=v.analyze(raw)
   assert abs(pred['presence']-float(r['score']))<1e-5
   assert bool(pred['probs'])==(pred['state']=='possible')
   if pred['state']!='possible':assert 'part' not in pred
   stats[y,pred['state'],bool(m[n]),pred['second']]+=1
   allrows.append([n,y,int(bool(m[n])),r['score'],pred['state'],int(pred['second']),int(pred['state']=='possible')])
   if len(allrows)%80==0:print(len(allrows),flush=True)
print(stats)
with (w/'measure.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.writer(f,delimiter=';');wr.writerow(['file','label','v2_mask','score','state','repeat','v3_auto']);wr.writerows(allrows)

