"""Требуются scikit-learn и NumPy. Запуск после prepare.py."""
from pathlib import Path
import numpy as np,csv,json
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
w=Path(__file__).resolve().parent
data=np.load(w/'gatefull.npz')
x=data['x'];rows=data['rows']
y=rows[:,2].astype(int)
tr=np.array(['training/' in a[0] for a in rows])
print(x.shape,np.bincount(y[tr]),np.bincount(y[~tr]))
cv=StratifiedKFold(5,shuffle=True,random_state=42)
m=LogisticRegression(C=10,max_iter=2000,random_state=42,class_weight='balanced')
pr=cross_val_predict(m,x[tr],y[tr],cv=cv,method='predict_proba')[:,1]
print('cv',roc_auc_score(y[tr],pr),np.percentile(pr[y[tr]==0],[90,95,97,99]))
high=max(.75,float(np.ceil(np.percentile(pr[y[tr]==0],97)*100)/100))
low=min(.25,float(np.floor(np.percentile(pr[y[tr]==1],3)*100)/100))
print('thresholds',low,high)
m.fit(x[tr],y[tr])
np.savez(w/'presence.npz',coef=m.coef_[0],offset=m.intercept_[0],low=low,high=high)
s=m.predict_proba(x)[:,1]
for k in [0,1]:
 scores=s[(~tr)&(y==k)]
 print(k,len(scores),(scores<=low).sum(),((scores>low)&(scores<high)).sum(),(scores>=high).sum())
print('validation ROC-AUC',roc_auc_score(y[~tr],s[~tr]))
with (w/'presence.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.writer(f,delimiter=';');wr.writerow(['path','sha256','label','score','state'])
 for (name,h,actual),val in zip(rows[~tr],s[~tr]):
    wr.writerow([name,h,actual,round(float(val),8),'clear' if val<=low else 'check' if val<high else 'possible'])

