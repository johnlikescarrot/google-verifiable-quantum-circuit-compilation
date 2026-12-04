import sys,json,kickmix as km
from verify_submission_invsqrt import verify,ProblemSpecInvSqrt
spec=ProblemSpecInvSqrt.for_n_p(10,shots_per_x=1)
r=verify(km.Circuit.from_file('inv_three.kmb'),spec,seed=42,batch_size=42924,max_workers=2)
print(json.dumps(r),flush=True);json.dump(r,open('t_official_1shot.json','w'),indent=2)
