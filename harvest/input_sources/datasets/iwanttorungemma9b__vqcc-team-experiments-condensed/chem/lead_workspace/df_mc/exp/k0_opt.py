import sys, time, importlib.util
sys.path.insert(0,'/workspaces/dfthc_work/df_mc/tools')
from seq_zplan import solve_seq
spec = importlib.util.spec_from_file_location('st', '/workspaces/dfthc_work/df_mc/exp/seq_test_lib.py'); st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
nd = st.needs_of(0)
for P in (3, 4, 5, 6):
    t0 = time.time(); r = solve_seq(nd, P, 8, time_limit=600)
    print('k0 P', P, r['computes'], r['phases'], r['status'][:45], r['bound'], f'{time.time()-t0:.0f}s', flush=True)
