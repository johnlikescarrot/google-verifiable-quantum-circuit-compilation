"""Generate the exact all-domain/all-outcome basis + 41-feature checker."""
from pathlib import Path
import argparse,json
W=Path('/workspaces/dfthc_work/sol_inv2')
p=argparse.ArgumentParser();p.add_argument('candidate');p.add_argument('--tag',required=True);a=p.parse_args()
parameters=json.loads((W/f'out/candidates/{a.candidate}/parameters.json').read_text())
boundary=parameters['recovery_actual_boundary']
s=(W/'out/tools/rank_liveness_exact.py').read_text()
s=s.replace("(W/'out/public.kmx')",f"(W/'out/candidates/{a.candidate}/invsqrt.kmx')")
s=s.replace(' if n in [23421,31987,46923]:check_boundary(n)',' # Public boundary assertions omitted for rewritten schedule.')
s=s.replace('out/analysis/rank_basis_all_outcomes_',f'out/analysis/{a.tag}_basis_').replace('out/analysis/rank_liveness_',f'out/analysis/{a.tag}_liveness_')
insertion='''from fractions import Fraction
sys.path.insert(0,str(W/'sol_a/builder'))
from numeric_model import load_data,features
reference_codes,_=features(xs,*load_data()[1:])
expected_rotation_features=[pack((reference_codes>>np.uint64(40-j))&1) for j in range(41)]
rotation_index=0;rotation_errors=[]
expected_exponent=np.floor(np.log2(xs)).astype(np.uint64)
expected_address=(((xs<<(21-expected_exponent))>>14)&127)|((1-(expected_exponent&1))<<7)
expected_q43_table=int(json.loads((W/'sol_a/builder/truth_15270.json').read_text())['q43'],16)
expected_q43=pack(np.array([(expected_q43_table>>j)&1 for j in range(256)],dtype=np.uint8)[expected_address.astype(int)])
'''
s=s.replace('live_mask=(1<<22)-1',insertion+'\nlive_mask=(1<<22)-1')
s=s.replace(" elif op in ('Z','CZ','CCZ','NEG','Z_POW'):pass", """ elif op in ('Z','CZ','CCZ','NEG','Z_POW'):
  if op=='Z_POW' and Fraction(p[2])%Fraction(1,4):
   error=same(q[ids[0]],{1:expected_rotation_features[rotation_index]})
   if error:rotation_errors.append(dict(rotation=rotation_index,line=n,witness=error))
   rotation_index+=1""")
s=s.replace(' if n%500==0 or len(bdd.var)',f" if n=={boundary}:checks['q43_restore']=same(q[43],{{1:expected_q43}})\n if n%500==0 or len(bdd.var)")
s=s.replace("checks['final_errors']=", "checks['rotation_feature_errors']=rotation_errors;checks['rotation_features_checked']=rotation_index\nchecks['final_errors']=")
s=s.replace("scope='basis-only, all independent HMR outcomes'","scope='basis and 41 arbitrary-rotation features, all independent HMR outcomes'")
(W/f'out/tools/check_{a.tag}_exact.py').write_text(s)
