import modal, json, pickle, sys, time
from refit_app import app, refit_job
jobs = []
for seed in range(0):
    jobs.append((45, seed, 0.0199999985, [0.0, 0.02, 0.05, 0.1, 0.2, 0.3][seed], 14, 300, 900.0))
for seed in range(4):
    jobs.append((46, 100 + seed, 0.0199999985, [0.0, 0.02, 0.05, 0.1][seed], 14, 300, 900.0))
if __name__ == "__main__":
    t = time.time()
    with modal.enable_output():
        with app.run():
            res = list(refit_job.starmap(jobs, return_exceptions=True))
    out = []
    for j, r in zip(jobs, res):
        if isinstance(r, Exception):
            print(j, 'EXC', r); continue
        print(j[:4], 'lam_eff', r.get('lam_eff'), 'last', r['logs'][-1] if r['logs'] else None)
        out.append(r)
    pickle.dump(out, open('/workspaces/dfthc_work/candidates/multistart_c46.pkl', 'wb'))
    print('wall', time.time() - t)
