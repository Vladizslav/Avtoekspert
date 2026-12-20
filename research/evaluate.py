"""Повторный запуск в среде проекта по локальной папке летней работы."""
import sys,hashlib,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from vision import *
p=Path(sys.argv[1])
v=Vision()
if '--summer' in sys.argv:v.seg=session('summer.onnx')
def sha(f):return hashlib.sha256(f.read_bytes()).digest()
known={sha(f) for f in (p/'dataset/training').glob('*/*')}
cm=np.zeros((3,3),int)
clean=np.zeros_like(cm)
with (ROOT/'research/severity.csv').open('w',newline='') as f:
    out=csv.writer(f,delimiter=';');out.writerow(['file','actual','prediction','duplicate'])
    for file in sorted((p/'dataset/validation').glob('*/*')):
        im=Image.open(file).convert('RGB').resize((224,224),Image.Resampling.NEAREST)
        pred=embed(v.cls,im)[0].argmax()
        actual=int(file.parent.name[:2])-1
        cm[actual,pred]+=1
        dup=sha(file) in known
        if not dup:clean[actual,pred]+=1
        out.writerow([str(file.relative_to(p)),actual,pred,int(dup)])
print(cm,clean)
with (ROOT/'research'/('summer.csv' if '--summer' in sys.argv else 'segmentation.csv')).open('w',newline='') as f:
    wr=csv.writer(f,delimiter=';');wr.writerow(['split','file','regions','union_pct','iou'])
    for split in ['train','val']:
        d=json.loads((p/split/('COCO_'+split+'_annos.json')).read_bytes())
        from PIL import ImageDraw
        for img in d['images']:
            file=p/split/'images'/img['file_name']
            gt=Image.new('L',(1024,1024))
            draw=ImageDraw.Draw(gt)
            for a in d['annotations']:
                if a['image_id']==img['id']:
                    for poly in a['segmentation']:draw.polygon(poly,fill=1)
            masks=segment(v.seg,Image.open(file).convert('RGB'))
            yy=np.zeros((1024,1024),bool)
            for mask in masks:
                layer=Image.open(io.BytesIO(base64.b64decode(mask['png']))).getchannel('A')
                yy|=np.asarray(layer.resize(gt.size,Image.Resampling.NEAREST))>0
            aa=np.asarray(gt)>0
            wr.writerow([split,file.name,len(masks),round(100*yy.mean(),5),round((aa&yy).sum()/max(1,(aa|yy).sum()),6)])


