r"""Запуск из Winter: runtime\python.exe research\fit.py путь_к_Car_Damage_Project1"""
import sys,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from vision import *
p=Path(sys.argv[1])
# Предварительная визуальная разметка главного повреждения кадра. Не экспертная оценка.
# 1 вмятина, 2 следы трения/царапина, 3 смешанное или сложное повреждение.
# D дверь, F передний бампер, B задний бампер, H капот, W крыло, T крышка багажника.
labels="""2B1 4F1 5F3 6F3 7D3 10D3 13T1 14F1 15T1 16D2 17D1 18D3 19B2 20W1 21W1 23W3 25W3 26H3 27H1 29H1 30B3 31H3 34F3 36T1 37T1 38B3 39D1 40W2 41H3 43F3 44W3 46H1 47H1 49B1 50H1 51H1 52H1 53D3 54D3 55D1 56H1 57B1 58W3 59F2 61T1 63T1 64B2 68D1 69B1 70F3 71F3 73W1 75W1 76F2 77W2 80D3
1B1 3B2 8W3 9D3 22W1 24B3 32B3 42W1 62D2 74W1 78W3"""
model=session('severity.onnx' if '--baseline' in sys.argv else 'features.onnx')
rows=[]
for tok in labels.split():
    num=int(tok[:-2]);name=f'{num}.jpg'
    split='train' if (p/'train'/'images'/name).is_file() else 'val'
    im=Image.open(p/split/'images'/name).convert('RGB')
    vec=embed(model,im)[1] if '--baseline' in sys.argv else features(model,im)
    rows.append((split,num,tok[-2],int(tok[-1]),vec))
train=[r for r in rows if r[0]=='train']
bank={k:np.array(a) for k,a in zip(['id','part','kind','x'],zip(*(r[1:] for r in train)))}
if '--baseline' not in sys.argv:np.savez(ROOT/'models/bank.npz',**bank)
with (ROOT/'research'/('baseline.csv' if '--baseline' in sys.argv else 'labels.csv')).open('w',newline='',encoding='utf-8-sig') as f:
    wr=csv.writer(f,delimiter=';');wr.writerow(['split','id','part','kind','pred_part','pred_kind','neighbors'])
    for split,n,part,kind,v in rows:
        rec=vote(v,bank) if split=='val' else None
        pred=[rec['part'][0],rec['kind'][0],str(rec['near'])] if rec else ['','','']
        wr.writerow([split,n,part,kind,*pred])
        if rec:print(n,part,kind,pred)
print(len(train),len(rows))



