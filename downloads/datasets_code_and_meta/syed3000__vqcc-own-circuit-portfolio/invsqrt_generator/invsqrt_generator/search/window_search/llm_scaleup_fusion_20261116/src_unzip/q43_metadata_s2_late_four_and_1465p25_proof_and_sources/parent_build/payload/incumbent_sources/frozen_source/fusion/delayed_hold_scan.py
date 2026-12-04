# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Seek a delayed affine capture of the carry product reused at endpoint entry."""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--circuit',type=Path,required=True);ap.add_argument('--live',type=Path,required=True);ap.add_argument('--earlier',type=int,required=True);ap.add_argument('--later',type=int,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    ops,regs=kmsim.parse(a.circuit.read_text());qw=kmsim.quantum_wires(ops);live=np.load(a.live);s=kmsim.Sim(ops,regs['x']);sampler=kmsim.Sampler(s,count=4096);s.run(stop=a.earlier)
    first=ops[a.earlier];assert first[0]=='CCX';truth=s.get(first[1][0])&s.get(first[1][1]);records=[]
    suffix=np.maximum.accumulate(live[a.earlier:a.later+1][::-1])[::-1]
    candidates=[i for i in range(a.earlier+1,a.later) if suffix[i-a.earlier]<45]
    print('candidate_positions',len(candidates),candidates[:3],flush=True)
    pos=a.earlier
    for i in candidates:
        s.run(start=pos,stop=i);pos=i
        rel=kmsim.affine_relation(s,sampler,truth,qw)
        if rel is not None:
            holders=[w for w in qw if not s.get(w).any() and all(w not in op[1] for op in ops[i:a.later])]
            record={'capture_op':i,'capture_line':ops[i][4],'relation_wires':rel[0],'relation_constant':int(rel[1]),'holders':holders,'remaining_live_peak':int(suffix[i-a.earlier])};records.append(record);print(record,flush=True)
    result={'status':'FULL_DOMAIN_AFFINE_CAPTURE_CANDIDATES_NOT_PHASE_PROOF','inputs_checked':s.n,'earlier_op':a.earlier,'later_op':a.later,'candidate_positions':len(candidates),'findings':records};a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
