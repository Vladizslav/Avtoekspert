"""Fine-tune summer YOLO on the training split only. Run in an environment with PyTorch and ultralytics."""
import sys,os,shutil,json
from pathlib import Path
w=Path.cwd().resolve()
os.environ.update(YOLO_CONFIG_DIR=str(w/'config'),YOLO_OFFLINE='true',OMP_NUM_THREADS='2')
from ultralytics import YOLO
import torch
torch.set_num_threads(3)
p=Path(sys.argv[1]).resolve()
if __name__=='__main__':
    root=w/'tune_data'
    for k in ['images','labels']:(root/k).mkdir(parents=True,exist_ok=True)
    data=json.loads((p/'train/COCO_train_annos.json').read_bytes())
    for item in data['images']:
        n=item['file_name']
        if n in ['33.jpg','48.jpg','79.jpg']:continue
        shutil.copy(p/'train/images'/n,root/'images'/n)
        with (root/'labels'/n.replace('.jpg','.txt')).open('w') as f:
            for a in data['annotations']:
                if a['image_id']==item['id']:
                    for poly in a['segmentation']:
                        f.write('0 '+' '.join(str(v/1024) for v in poly)+'\n')
    assert len(list((root/'images').glob('*.jpg')))==56
    # Framework requires val path. It points at train. Its internal metrics are NOT used.
    (root/'data.yaml').write_text('path: '+root.as_posix()+'\ntrain: images\nval: images\nnames: [damage]\n',encoding='utf-8')
    model=YOLO(p/'best_yolo.pt')
    model.train(data=str(root/'data.yaml'),epochs=64,imgsz=640,batch=4,workers=0,device=0,optimizer='AdamW',lr0=.00035,seed=42,amp=False,project=str(w/'runs'),name='winter64',mosaic=.3,close_mosaic=3,plots=False,cache=False,val=False,verbose=False,save=True)
    last=YOLO(model.trainer.last)
    print(last.export(format='onnx',opset=18,imgsz=640,device='cpu',simplify=False))


