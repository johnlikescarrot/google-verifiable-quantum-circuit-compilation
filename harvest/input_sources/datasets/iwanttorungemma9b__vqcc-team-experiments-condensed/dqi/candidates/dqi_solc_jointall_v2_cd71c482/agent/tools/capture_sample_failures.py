"""Replay hash/salt samples on a selected KMB and preserve failing inputs.

Uses the unchanged verifier's sampler and identical RNG/simulator seeds.
The selected KMB can differ from the hash that determines the sample.
"""
import argparse,sys,os,json,numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode=True
sys.path.insert(0,os.environ['DQI_VERIFIERS'])
import kickmix as km
import dqi.verify_submission_dqi as V
CIRC=None;SPEC=None;TABLES=None;WP=None;REGS=None
def initialize(path):
    global CIRC,SPEC,TABLES,WP,REGS
    CIRC=km.Circuit.from_file(path)
    SPEC=V.ProblemSpecDQI(m=V.DEFAULT_M,n=V.DEFAULT_N,degree=V.DEFAULT_DEGREE,r=V.DEFAULT_R,num_shots=V.DEFAULT_NUM_SHOTS)
    TABLES=V.FieldTables(km.GF2Field(SPEC.degree))
    WP=V.optimal_dqi_weights(SPEC.m,SPEC.max_errors,SPEC.degree,SPEC.r)**2
    REGS=V.validate_registers(CIRC,SPEC)
def batch(task):
    start,rng_seed,sim_seed=task
    spec,tables,wp=SPEC,TABLES,WP
    rng=np.random.default_rng(rng_seed)
    syn,mb,phases=V.sample_shots(spec,tables,rng,V.DEFAULT_BATCH_SIZE,wp)
    sq,eb,anc=REGS
    sim=km.Simulator(batch_size=V.DEFAULT_BATCH_SIZE,debug_print=False,counting_operations=False,seed=sim_seed)
    sim.use_same_registers_as(CIRC)
    inp=V.to_bits(syn,spec.degree)
    sim.write_across_shots(km.array(sq),inp)
    sim.write_across_shots(km.array(eb),V.to_bits(mb,spec.degree))
    sim.do(CIRC)
    diff=sim.read_across_shots(km.array(sq))^inp
    junk=sim.read_across_shots(anc)
    ve=diff.any(axis=0)|junk.any(axis=0)
    pe=(sim.read_phase_flipped_across_shots()^phases)&~ve
    failures=[]
    for j in np.flatnonzero(ve|pe):
        failures.append(dict(shot=start+int(j),value_bad=bool(ve[j]),phase_bad=bool(pe[j]),
            batch_start=start,rng_seed=rng_seed,sim_seed=sim_seed,
            syndrome=syn[j].tolist(),mbuc=mb[j].tolist(),expected_phase=bool(phases[j])))
    return failures
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--kmb',required=True);ap.add_argument('--sample-sha',required=True)
    ap.add_argument('--salt',required=True);ap.add_argument('--out',required=True);ap.add_argument('--workers',type=int,default=2)
    ap.add_argument('--batches',help='optional comma-separated batch starts')
    args=ap.parse_args();assert args.workers<=2
    out=Path(args.out);assert not out.exists()
    seed=V._initial_seed(args.sample_sha,args.salt)
    starts=list(range(0,V.DEFAULT_NUM_SHOTS,V.DEFAULT_BATCH_SIZE))
    seeds=np.random.SeedSequence(seed,pool_size=8).generate_state(8*len(starts),dtype=np.uint64).reshape(-1,2,4)
    selected=None if args.batches is None else set(map(int,args.batches.split(',')))
    tasks=[(s,int.from_bytes(seeds[i,0],'little'),int.from_bytes(seeds[i,1],'little')) for i,s in enumerate(starts)
           if selected is None or s in selected]
    allbad=[]
    with ProcessPoolExecutor(args.workers,initializer=initialize,initargs=(args.kmb,)) as pool:
        for j,failures in enumerate(pool.map(batch,tasks)):
            allbad.extend(failures)
            if failures:print('FAILURES',[(x['shot'],x['value_bad'],x['phase_bad']) for x in failures],flush=True)
            if j%50==0:print('BATCH',j,'of',len(tasks),flush=True)
    result=dict(kmb=args.kmb,sample_sha=args.sample_sha,salt=args.salt,batches=len(tasks),failures=allbad)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print('DONE',len(allbad),'failed shots',flush=True)
if __name__=='__main__':main()
