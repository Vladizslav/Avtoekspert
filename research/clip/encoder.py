"""Признаки CLIP, кадр и область по объединению масок YOLO. Без облачного API."""
from PIL import Image,ImageOps
import io,base64,numpy as np
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)
def describe(im,encoder):
    rgb=ImageOps.pad(im.convert('RGB'),(224,224),method=Image.Resampling.BICUBIC,color=(122,116,104))
    x=np.asarray(rgb,np.float32)/255
    x=(x-np.array([.48145466,.4578275,.40821073],np.float32))/np.array([.26862954,.26130258,.27577711],np.float32)
    return norm(encoder.run(None,{'pixel_values':x.transpose(2,0,1)[None]})[0][0])
def crop(im,masks):
    bounds=[]
    for mask in masks:
        m=Image.open(io.BytesIO(base64.b64decode(mask['png']))).getchannel('A')
        bounds.append(np.array(m.getbbox())/np.array([m.width,m.height]*2))
    if not bounds:return im
    x,y=np.min(bounds,axis=0)[:2]*im.size
    u,v=np.max(bounds,axis=0)[2:]*im.size
    w,h=im.size
    side=min(max(w,h),max(min(w,h)*.42,1.55*max(u-x,v-y)))
    left=max(0,min(w-side,(x+u-side)/2));top=max(0,min(h-side,(y+v-side)/2))
    return im.crop((round(left),round(top),min(w,round(left+side)),min(h,round(top+side))))

