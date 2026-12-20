import csv
from pathlib import Path
from collections import Counter
p=Path(__file__).parent
def read(name):return list(csv.DictReader((p/(name+'.csv')).open(encoding='utf-8-sig'),delimiter=';'))
for f in ['summer','epoch16','segmentation']:
    v=[r for r in read(f) if r['split']=='val']
    print(f,len(v),sum(int(r['regions'])>0 for r in v),sum(float(r['iou']) for r in v)/len(v),sum(float(r['iou'])>.5 for r in v))
for f in ['baseline','labels']:
    v=[r for r in read(f) if r['split']=='val']
    print(f,len(v),{k:sum(r[k]==r['pred_'+k] for r in v) for k in ['part','kind']})
a=read('severity')
for rows in [a,[r for r in a if r['duplicate']=='0']]:
    print('severity',len(rows),sum(r['actual']==r['prediction'] for r in rows))
for f,k in [('cases','outcome'),('weights','winner')]:
    rows=read(f);print(f,len(rows),Counter(r[k] for r in rows))

