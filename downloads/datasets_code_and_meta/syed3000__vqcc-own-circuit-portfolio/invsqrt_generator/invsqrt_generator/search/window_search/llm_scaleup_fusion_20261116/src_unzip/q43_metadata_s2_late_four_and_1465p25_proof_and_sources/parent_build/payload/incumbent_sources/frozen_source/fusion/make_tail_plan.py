# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Extract a native replay plan from a checked decoder, with full-domain zero-wire cuts."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--circuit',type=Path,default=HERE/'rebuilt_t17/t17.kmx');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    raw=(HERE/'runtime/runs/baseline_raw/t13raw.kmx').read_text();text=a.circuit.read_text()
    rops,regs=kmsim.parse(raw);ops,regs=kmsim.parse(text)
    build=json.loads((HERE/'runtime/runs/baseline_raw/t13raw.build.json').read_text())
    cuts={c['name']:c for c in build['cuts']}
    def locate(name):
        c=cuts[name];line=rops[c['instruction_cut']][4]-1
        pattern='\n'.join(raw.splitlines()[line:line+15]);assert text.count(pattern)==1
        line=text[:text.index(pattern)].count('\n')+1
        return next(i for i,op in enumerate(ops) if op[4]==line)
    start=locate('A_restored');end=locate('raw_root_restored_with_paid_R')
    entry={w:[role,i] for role,ww in cuts['A_restored']['owners'].items() for i,w in enumerate(ww) if w!='None'}
    final=cuts['raw_root_restored_with_paid_R']['owners']
    s=kmsim.Sim(ops,regs['x']);s.run(stop=start)
    original=kmsim.Sim(rops,regs['x']);original.run(stop=cuts['A_restored']['instruction_cut'])
    for w in kmsim.quantum_wires(ops):assert np.array_equal(s.get(w),original.get(w)),('entry differs',w)
    live=set(entry);peak=len(live);plan=[];defined=set();external=set()
    for i in range(start,end):
        kind,args,cond,angle,line=ops[i];assert angle is None
        qs=[x for x in args if x.startswith('q')];bs=[x for x in args if x.startswith('b')]
        if cond and cond not in defined:external.add(cond)
        if kind=='HMR':defined.add(bs[0])
        live.update(qs);peak=max(peak,len(live))
        plan.append([kind,qs,bs,cond]);s.step(i)
        for w in dict.fromkeys(qs):
            if not s.get(w).any() and w in live:
                live.remove(w);plan.append(['ZERO',w])
    original.run(start=cuts['A_restored']['instruction_cut'],stop=cuts['raw_root_restored_with_paid_R']['instruction_cut'])
    for w in kmsim.quantum_wires(ops):assert np.array_equal(s.get(w),original.get(w)),('exit differs',w)
    exitw={w for ww in final.values() for w in ww if w!='None'};assert live==exitw,(live-exitw,exitw-live)
    assert not external,external
    result={'status':'FULL_DOMAIN_CLASSICAL_BOUNDARY_AND_ZERO_CHECK_NOT_PHASE_PROOF','inputs_checked':s.n,'source':str(a.circuit),'source_sha256':hashlib.sha256(a.circuit.read_bytes()).hexdigest(),'lo':start,'hi':end,'entry_owner':entry,'external_bits':[],'ccx':sum(item[0]=='CCX' for item in plan),'plan':plan,'exit_owners':final,'peak_live':peak}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ('plan','entry_owner','exit_owners')},flush=True)
if __name__=='__main__':main()
