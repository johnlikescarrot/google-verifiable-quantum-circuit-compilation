import sys; sys.path.insert(0,'work'); sys.path.insert(0,'verifiers')
import time, argparse
ap=argparse.ArgumentParser(); ap.add_argument('--m',type=int,default=63); ap.add_argument('--n',type=int,default=10); ap.add_argument('--shots',type=int,default=512); ap.add_argument('--salt',default='dqi-test-1')
args=ap.parse_args()
from build_dqi import build_reference_circuit
from dqi.verify_submission_dqi import verify, ProblemSpecDQI
t=time.time(); c=build_reference_circuit(m=args.m, n=args.n, degree=12)
print(f'built m={args.m} n={args.n}: qubits={c.num_qubits} {c.operation_statistics()} in {time.time()-t:.1f}s', flush=True)
spec=ProblemSpecDQI(m=args.m, n=args.n, degree=12, r=2016, num_shots=args.shots)
res=verify(c, spec, salt=args.salt, batch_size=256)
print(res)
