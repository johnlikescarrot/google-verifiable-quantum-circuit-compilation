import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemlib import *
P = Problem(sys.argv[1]); m = P.official(P.z['W'].astype(np.float64), P.z['H2_I'].astype(np.float64))
TQ = float(os.environ.get('TQ', str(13436 * 405)))
print(json.dumps(m)); print('cost %.6f' % (m['lambda_eff'] * TQ))
