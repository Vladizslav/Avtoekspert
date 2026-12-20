"""Локальный вывод двух моделей и поиск аналогов. Координаты нормированы к кадру."""
from pathlib import Path
import io,base64,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image, ImageOps
import onnxruntime as rt
ROOT=Path(__file__).resolve().parent
def session(name):
    opt=rt.SessionOptions()
    opt.intra_op_num_threads=3
    return rt.InferenceSession(str(ROOT/'models'/name),sess_options=opt,providers=['CPUExecutionProvider'])
def run(model,x):
    return model.run(None,{model.get_inputs()[0].name:x})
def embed(model,im):
    x=np.asarray(im.resize((224,224)),np.float32)/127.5-1
    probs,f=run(model,x[None])
    return probs[0],f[0]/max(np.linalg.norm(f[0]),1e-8)
def features(model,im):
    x=np.asarray(im.resize((224,224)),np.float32)/255
    x=(x-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
    f=run(model,x.transpose(2,0,1)[None])[0][0]
    return f/max(np.linalg.norm(f),1e-8)
def vote(f,b):
    similarity=b['x']@f
    ids=np.argsort(-similarity,kind='stable')
    ids=ids[similarity[ids]<0.99999][:3]
    def pick(key):
        a=b[key][ids].tolist()
        return [max(a,key=a.count),max(a.count(i) for i in a)]
    return dict(part=pick('part'),kind=pick('kind'),near=b['id'][ids].tolist())
def segment(model,im):
    k=640/max(im.size)
    w,h=[max(1,round(v*k)) for v in im.size]
    l,t=(640-w)//2,(640-h)//2
    padded=Image.new('RGB',(640,640),(114,114,114))
    padded.paste(im.resize((w,h),Image.Resampling.BILINEAR),(l,t))
    pred,proto=run(model,(np.asarray(padded,np.float32).transpose(2,0,1)/255.)[None])
    boxes=pred[0].T
    boxes=boxes[boxes[:,4]>=.2]
    boxes=boxes[(-boxes[:,4]).argsort()]
    masks=[];kept=[]
    for row in boxes:
        x,y,a,b,conf=map(float,row[:5])
        x1,y1,x2,y2=x-a/2,y-b/2,x+a/2,y+b/2
        def iou(box):
            u,v,r,s=box
            inter=max(0,min(r,x2)-max(u,x1))*max(0,min(s,y2)-max(v,y1))
            return inter/max(1e-8,a*b+(r-u)*(s-v)-inter)
        if any(iou(box)>.7 for box in kept):continue
        logits=(row[5:]@proto[0].reshape(32,-1)).reshape(160,160)
        yy,xx=np.ogrid[:160,:160]
        logits*=((xx>=x1/4)&(xx<x2/4)&(yy>=y1/4)&(yy<y2/4))
        m=Image.fromarray(logits).resize((640,640),Image.Resampling.BILINEAR).crop((l,t,l+w,t+h))
        binary=np.asarray(m)>0
        if not binary.any():continue
        kept.append((x1,y1,x2,y2))
        alpha=Image.fromarray(binary.astype(np.uint8)*145)
        layer=Image.new('RGBA',(w,h),(255,107,0,0))
        layer.putalpha(alpha)
        buf=io.BytesIO();layer.save(buf,format='PNG')
        masks.append(dict(png=base64.b64encode(buf.getvalue()).decode(),conf=conf,area=float(binary.mean()*100)))
        if len(kept)==10:break
    return masks
from encoder import describe,crop,norm
def union_layer(masks):
    """Объединение без двойного счёта пересечений в сетке вывода YOLO."""
    if not masks:return None
    if len(masks)==1:return dict(png=masks[0]['png'],area=masks[0]['area'])
    layers=[np.asarray(Image.open(io.BytesIO(base64.b64decode(m['png']))).getchannel('A')) for m in masks]
    union=np.maximum.reduce(layers)
    layer=Image.new('RGBA',(union.shape[1],union.shape[0]),(255,108,0,0))
    layer.putalpha(Image.fromarray(union))
    buf=io.BytesIO();layer.save(buf,format='PNG')
    return dict(png=base64.b64encode(buf.getvalue()).decode(),area=float((union>0).mean()*100))

def mirror_masks(masks):
    for m in masks:
        layer=ImageOps.mirror(Image.open(io.BytesIO(base64.b64decode(m['png']))))
        buf=io.BytesIO();layer.save(buf,format='PNG')
        m['png']=base64.b64encode(buf.getvalue()).decode()
    return masks

class Vision:
    def __init__(self):
        self.cls=session('severity.onnx')
        self.seg=session('damage.onnx')
        self.encoder=session('clip.onnx')
        self.gate=dict(np.load(ROOT/'models/presence.npz',allow_pickle=False))
        self.heads=dict(np.load(ROOT/'models/heads.npz',allow_pickle=False))
    def rank(self,whole,local):
        output={}
        for key,labels in [('part','DFBHWT'),('kind','123')]:
            alpha=self.heads[key+'_alpha']
            scores=norm(alpha*whole+(1-alpha)*local)@self.heads[key]
            order=scores.argsort()[::-1]
            output[key]=[labels[i] for i in order[:2]]
        return output
    def analyze(self,raw):
        with Image.open(io.BytesIO(raw),formats=['JPEG','PNG','WEBP']) as src:
            if src.width*src.height>25000000:raise ValueError('image too large')
            im=ImageOps.exif_transpose(src).convert('RGB')
        whole=describe(im,self.encoder)
        score=float(1/(1+np.exp(-(whole@self.gate['coef']+self.gate['offset']))))
        state='clear' if score<=self.gate['low'] else 'check' if score<self.gate['high'] else 'possible'
        result=dict(state=state,presence=score,review=False,second=False,masks=[],union=None,probs=None)
        if state=='clear':return result
        masks=segment(self.seg,im)
        if state=='possible' and not masks:
            masks=mirror_masks(segment(self.seg,ImageOps.mirror(im)))
            result['second']=True
        if not masks:
            result['state']='unlocated' if state=='possible' else 'check'
            return result
        result.update(masks=masks,union=union_layer(masks))
        if state=='check':
            result['review']=True
            return result
        prob,_=embed(self.cls,im)
        local=describe(crop(im,masks),self.encoder)
        main=self.rank(whole,local)
        for mask in masks:
            mask['suggest']=main if len(masks)==1 else self.rank(whole,describe(crop(im,[mask]),self.encoder))
        result.update(probs=prob.tolist(),**main)
        return result
