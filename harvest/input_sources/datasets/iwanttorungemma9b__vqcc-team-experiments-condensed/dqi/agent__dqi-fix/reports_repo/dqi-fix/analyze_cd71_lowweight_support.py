import glob,json,hashlib
import numpy as np
root='/home/user/work/out/dqi-fix/cd71-lowweight-support-grid-download/cd71-lowweight-support-grid/code/out/support-grid'
npz=glob.glob('/home/user/work/out/dqi-fix/cd71-lowweight-support-grid-download/**/support-grid.npz',recursive=True)[0]
inp=np.load(npz,allow_pickle=False); tr=np.load(root+'/branch-trace.npz',allow_pickle=False); meta=json.load(open(root+'/trace-report.json'))
names=[x['name'] for x in meta['checkpoints']]; qi=names.index('extract');ui=names.index('unsynthesis')
q=tr['checkpoint_q'];weights=inp['weight'];failing=meta['final_value_errors_by_column'];rows=[]
for w in range(36):
    ids=np.flatnonzero(weights==w)
    if not len(ids):continue
    signatures=[]
    for col in ids:
        d=np.flatnonzero(q[qi,:,col]^q[ui,:,col]).astype(int).tolist()
        signatures.append(d)
    rows.append({'weight':int(w),'cases':len(ids),'value_errors':int(sum(failing[int(i)] for i in ids)),
                 'residual_bit_counts':[len(x) for x in signatures],
                 'residual_supports_identical':len({tuple(x) for x in signatures})==1,
                 'residual_supports':[x for x in signatures]})
out={'kmb_sha256':'cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671',
     'input_npz_sha256':hashlib.sha256(open(npz,'rb').read()).hexdigest(),
     'trace_npz_sha256':hashlib.sha256(open(root+'/branch-trace.npz','rb').read()).hexdigest(),
     'checkpoints':names,'total_cases':len(weights),'lowweight_cases':int(sum(weights<=17)),
     'lowweight_value_errors':int(sum(int(failing[i]) for i in np.flatnonzero(weights<=17))),
     'controls':int(sum(weights>=18)),'control_value_errors':int(sum(int(failing[i]) for i in np.flatnonzero(weights>=18))),
     'per_weight':rows}
json.dump(out,open('/home/user/work/out/dqi-fix/cd71-lowweight-support-analysis.json','w'),indent=2)
print('lowweight',out['lowweight_value_errors'],'/',out['lowweight_cases'],'controls',out['control_value_errors'],'/',out['controls'])
for x in rows:print(x['weight'],x['cases'],x['value_errors'],x['residual_bit_counts'],'same',x['residual_supports_identical'])
