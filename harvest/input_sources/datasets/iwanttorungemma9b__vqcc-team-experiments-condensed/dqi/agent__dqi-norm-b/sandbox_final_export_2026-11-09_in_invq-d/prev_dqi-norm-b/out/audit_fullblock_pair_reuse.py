from collections import defaultdict
import json,re,sys
from pathlib import Path
import numpy as np
import kickmix as km
PUB=Path('/home/user/work/bundle/dqi_block_testbed/pub');OUT=Path('/home/user/work/out')
probes=np.load(PUB/'probe_g15rev.npz');entry=probes['snaps'][int(np.where(probes['lines']==53303149)[0][0])]
hdr=[]
for i in range(70):
 for q in range(12*i,12*i+12):hdr.append(f'APPEND_TO_REGISTER q{q} r{i}\n')
 hdr.append(f'REGISTER r{i} "S{i}"\n')
for q in range(840,892):hdr.append(f'APPEND_TO_REGISTER q{q} r70\n')
hdr.append('REGISTER r70 "W"\n');reg=km.Circuit(''.join(hdr));allq=km.array([km.q(i)for i in range(892)])
io=json.load(open(PUB/'blockio_g15.json'));source=(OUT/'rev_g15.kmx').read_text().splitlines();base=1106770
lo,hi=1106770,1157106
pair_occ=defaultdict(list)
for rel in range(lo,hi):
 m=re.match(r'CCX q(\d+) q(\d+) q(\d+)',source[rel-base])
 if m:
  a,b,t=map(int,m.groups());a,b=sorted((a,b));pair_occ[(a,b)].append((rel,t))
repeated={p for p,v in pair_occ.items()if len(v)>1}
seeds={}
for seed in (1,2,3):
 sim=km.Simulator(batch_size=entry.shape[1],seed=seed);sim.use_same_registers_as(reg);sim.write_across_shots(allq,entry)
 sim.do(km.Circuit(''.join(f'BIT_STORE0 {b}\n'for b in io['inputs'])))
 products={p:[]for p in repeated}
 for rel in range(lo,hi):
  line=source[rel-base];m=re.match(r'CCX q(\d+) q(\d+) q(\d+)',line)
  if m:
   a,b,t=map(int,m.groups());a,b=sorted((a,b));p=(a,b)
   if p in repeated:
    vals=sim.read_across_shots(km.array([km.q(a),km.q(b)]));products[p].append((vals[0].astype(np.uint8)&vals[1].astype(np.uint8)))
  sim.do(km.Circuit(line))
 rows=[]
 for pair,uses in pair_occ.items():
  if len(uses)<2:continue
  vals=products[pair];stable=all(np.array_equal(vals[0],v)for v in vals[1:])
  rows.append({'pair':list(pair),'uses':[{'line':a,'target':t}for a,t in uses],
   'same_AND_all_uses':stable,'AND_true_fraction_first_use':float(vals[0].mean())})
 seeds[str(seed)]={'repeated_pairs':len(rows),'repeated_uses':sum(len(r['uses'])for r in rows),
  'stable_pairs':sum(r['same_AND_all_uses']for r in rows),'pairs':rows}
out={'range':[lo,hi],'shots':entry.shape[1],'seeds':[1,2,3],'pair_metric':'same control-wire AND across every CCX occurrence for a control pair',
 'all_block_CCX':sum(len(v)for v in pair_occ.values()),'unique_control_pairs':len(pair_occ),'repeated_control_pairs':len(repeated),'seed_results':seeds,
 'interpretation':'This tests direct repeated-AND reuse among CCX gates. Stable sampled values are only necessary evidence for a reuse optimization; phase and full-channel equivalence remain required.'}
(OUT/'reverse_fullblock_pair_reuse.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({s:{k:v for k,v in d.items()if k!='pairs'}for s,d in seeds.items()},indent=2))
for s,d in seeds.items():
 print('seed',s,'stable pair summaries')
 print(json.dumps([r for r in d['pairs']if r['same_AND_all_uses']],indent=2))
