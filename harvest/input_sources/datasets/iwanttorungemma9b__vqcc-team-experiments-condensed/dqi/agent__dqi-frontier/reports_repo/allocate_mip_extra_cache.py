"""Integer allocation of exact certified product chains; no new identities."""
import argparse,json,time,shutil
from pathlib import Path
from bisect import bisect_right
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix
import hashlib
def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--scan',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--seconds',type=float,default=45)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--extra-qubits',type=int,choices=(0,1,2,3),default=0)
    a=p.parse_args();a.out.mkdir(exist_ok=False,parents=True);start=time.monotonic()
    e=np.load(a.scan/'events.npy',allow_pickle=False);g=np.load(a.scan/'zero_idle_intervals.npy',allow_pickle=False);original=json.loads((a.scan/'report.json').read_text())
    if a.extra_qubits:
        g=np.concatenate([g,np.array([[original['Q']+j,0,original['ops'],0]for j in range(a.extra_qubits)],np.int64)])
    groups={}
    for j,row in enumerate(e):groups.setdefault(tuple(map(int,row[1:4])),[]).append(j)
    available={}
    for q in sorted(set(map(int,g[:,0]))):
        rows=g[g[:,0]==q];rows=rows[np.argsort(rows[:,1])];available[q]=(rows[:,1].tolist(),rows)
    options=[];by_gate={};by_wire={}
    for ids in groups.values():
        for x in range(len(ids)-1):
            for y in range(x+1,min(len(ids),x+64)):
                uses=ids[x:y+1];first=int(e[uses[0],0]);last=int(e[uses[-1],0]);scope=int(e[uses[0],1]);gates=list(map(int,e[uses,8]))
                if len(set(gates))!=len(gates):continue
                for q,(starts,rows)in available.items():
                    k=bisect_right(starts,first)-1
                    if k<0 or int(rows[k,2])<=last or int(rows[k,3])not in(0,scope):continue
                    j=len(options);options.append(dict(cache=q,event_indices=uses,first=first,last=last,static_saving=y-x))
                    by_wire.setdefault(q,[]).append(j)
                    for gate in gates:by_gate.setdefault(gate,[]).append(j)
    rr=[];cc=[];row=0
    for ids in by_gate.values():
        if len(ids)>1:rr.extend([row]*len(ids));cc.extend(ids);row+=1
    for q,ids in by_wire.items():
        points={}
        for j in ids:
            c=options[j];points.setdefault(c['first'],[[],[]])[1].append(j);points.setdefault(c['last']+1,[[],[]])[0].append(j)
        active=set();last=None
        for point,(ends,begins)in sorted(points.items()):
            active.difference_update(ends);active.update(begins)
            if begins and len(active)>1:
                # Adjacent duplicate cliques are harmless but omitted.
                key=tuple(sorted(active))
                if key!=last:rr.extend([row]*len(key));cc.extend(key);row+=1;last=key
    matrix=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(row,len(options))).tocsc()
    costs=-np.array([c['static_saving']for c in options],float)
    print(json.dumps(dict(stage='SOLVING',variables=len(options),constraints=row,nonzeros=len(rr))),flush=True)
    result=milp(costs,integrality=np.ones(len(options)),bounds=Bounds(0,1),constraints=LinearConstraint(matrix,-np.inf,1),options={'time_limit':a.seconds,'mip_rel_gap':0.005,'threads':a.threads,'mip_heuristic_effort':0.5})
    if result.x is None:
        (a.out/'failure.json').write_text(json.dumps(dict(status='NO_PRIMAL_FOUND_WITHIN_BUDGET',message=result.message,seconds=time.monotonic()-start),indent=2)+'\n')
        raise RuntimeError(result.message)
    selected=np.flatnonzero(result.x>0.5);chains=[options[j]for j in selected]
    assert np.max(matrix@np.rint(result.x))<=1
    chains.sort(key=lambda c:c['first'])
    r={k:v for k,v in original.items()if k!='chains'};r.update(status='INTEGER_ALLOCATED_EXACT_CHAIN_PLAN_ONLY',extra_zero_qubits=a.extra_qubits,chains=chains,selected_chains=len(chains),static_savings=sum(c['static_saving']for c in chains),replaced_gates=sum(len(c['event_indices'])for c in chains),allocation_status=int(result.status),allocation_message=result.message,allocation_gap=float(result.mip_gap),allocation_dual_bound=float(result.mip_dual_bound),allocation_source_sha256=sha(__file__),seconds=time.monotonic()-start)
    for n in('events.npy','zero_idle_intervals.npy','scanner_source.py','identity_ops.npy'):
        if(a.scan/n).exists():shutil.copyfile(a.scan/n,a.out/n)
    (a.out/'report.json').write_text(json.dumps(r,indent=2)+'\n');shutil.copyfile(__file__,a.out/'allocator_source.py')
    print(json.dumps({k:v for k,v in r.items()if k!='chains'}),flush=True)


if __name__=='__main__':main()
