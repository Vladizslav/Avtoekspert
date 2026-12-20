import numpy as np,csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from encoder import norm
root=Path(__file__).parent
def read(n):return list(csv.DictReader((root/n).open(encoding='utf-8-sig'),delimiter=';'))
orig=read('labels.csv')
extra=read('extra.csv')
rows=orig+[dict(split=r['group'],id=r['filename'],kind=r['kind'],part=r['part']) for r in extra]
X=np.vstack([np.load(root/'features.npy'),np.load(root/'extra.npy')])
T=dict(np.load(root/'text.npz'))
mask=np.array([r['split']=='train' for r in rows])
n=int(mask.sum())
def metric(y,p):
 return (round(float(np.mean([2*((y==j)&(p==j)).sum()/((y==j).sum()+(p==j).sum()) for j in np.unique(y)])),5),int((y==p).sum()))
def tune(key,labels):
 y=np.array([labels.index(r[key]) for r in rows])[mask];Y=np.eye(len(labels))[y];print(key,Y.sum(axis=0))
 results=[]
 for alpha in [1,.75,.5,.25,0]:
    z=norm(alpha*X[mask,0]+(1-alpha)*X[mask,1])
    sim=z@z.T
    logits=z@T[key].T
    for penalty in [.03,.1,.3,1]:
        P=np.linalg.inv(sim+penalty*np.eye(n))
        f=Y-(P@Y)/np.diag(P)[:,None]
        for beta in [0,2,5,10,20,50]:
            s=f+beta*logits
            r=metric(y,s.argmax(axis=1))
            results.append((r,alpha,penalty,beta))
 print(sorted(results,reverse=True)[:3])
 return max(results)
def train_heads():
 heads={};srows=[]
 for k,labels in [('part','DFBHWT'),('kind','123')]:
    perf,alpha,reg,beta=tune(k,labels)
    z=norm(alpha*X[:,0]+(1-alpha)*X[:,1])
    Z=z[mask]
    y=np.array([labels.index(r[k]) for r in rows]);Y=np.eye(len(labels))[y[mask]]
    W=Z.T@np.linalg.solve(Z@Z.T+reg*np.eye(n),Y)+beta*T[k].T
    heads[k]=W;heads[k+'_alpha']=alpha
    for group in ['val','control']:
        keep=np.array([r['split']==group for r in rows]);preds=z[keep]@W
        print(group, k,metric(y[keep],preds.argmax(axis=1)),sum(a in b.argsort()[-2:] for a,b in zip(y[keep],preds)))
        for i,sc in zip(np.flatnonzero(keep),preds):
            inds=sc.argsort()[::-1]
            if group=='val':print(rows[i]['id'],labels[y[i]],' '.join(labels[j] for j in inds[:2]),round(sc[inds[0]]-sc[inds[1]],4))
            srows.append([group,rows[i]['id'],k,labels[y[i]],labels[inds[0]],labels[inds[1]]])
 np.savez(root/'heads.npz',**heads)
 with (root/'validation.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['group','id','task','actual','top1','top2']);w.writerows(srows)
if __name__=='__main__':train_heads()


