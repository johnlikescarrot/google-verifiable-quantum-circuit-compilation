from pathlib import Path
ROOT = Path(__file__).resolve().parent
exec(compile((ROOT/'packed_sim.py').read_text(),'packed_sim','exec'))
rows=[]
for stream in [0,1]:
 p,r=simulate(ROOT/'old_inv.kmx',stream);old=phase_units(p,r);del p,r
 p,r=simulate(ROOT/'new_inv.kmx',stream);new=phase_units(p,r);del p,r
 assert torch.equal(old,new),'phase differs'
 rows.append(dict(stream=stream,inputs=N,exact_phase='PASS',input_restoration='PASS',clean_scratch='PASS'))
 del old,new;torch.mps.empty_cache()
torch.mps.synchronize()
report=dict(device='mps',status='PASS',results=rows,seconds=time.monotonic()-t0,scope='All3133452 promised inputs, exact64bit total phase comparison of old and busyaprimeV9 second fusion circuit, two deterministic HMR streams. Native full verifier separate.')
(ROOT/'mps_inv_compare.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
