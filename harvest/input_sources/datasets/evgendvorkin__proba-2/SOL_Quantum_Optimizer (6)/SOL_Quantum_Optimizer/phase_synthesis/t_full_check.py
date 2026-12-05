import sys,json,numpy as np
sys.path.insert(0,'tools/vqcc-tools-main/scripts');import qhdl_bitsim as b
orig=b.load('inv.kmx');cand=b.load('inv_three.kmx');N=b.MAX_X;res=[]
for seed in [0,7,101,12345]:
 mode='zero' if seed==0 else seed
 a=b.BitSim(orig[0],num_qubits=orig[3],x_qubits=orig[2],outcome=mode,count_toffoli=True).run()
 c=b.BitSim(cand[0],num_qubits=cand[3],x_qubits=cand[2],outcome=mode,count_toffoli=True).run()
 r={'seed':mode,'rows':N,'equal':b.equal_runs(a,c),'before':b.contract(a),'after':b.contract(c),'active_b2190':int(np.bitwise_count(a._bit(2190)).sum())};print(json.dumps(r),flush=True);res.append(r);json.dump(res,open('t_full_check.json','w'),indent=2)
 assert r['equal'] and r['before']['phase_ok'] and r['after']['phase_ok'] and r['after']['scratch_clean'] and r['after']['x_restored'] and not r['after']['dirty']
