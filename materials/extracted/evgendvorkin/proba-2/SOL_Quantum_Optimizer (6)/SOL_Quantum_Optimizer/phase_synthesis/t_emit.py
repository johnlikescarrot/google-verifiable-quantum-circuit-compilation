import sys,json,kickmix,io,hashlib
from pathlib import Path
sys.path.insert(0,'tools/vqcc-tools-main/scripts');import qhdl_bitsim as b
ops,head,xq,nq=b.load('inv.kmx');j=json.load(open('t_three_candidate.json'));ins={};cond=' if b2190'
def add(i,line):ins.setdefault(i,[]).append(line+cond)
i,a,c=j['product'];add(i,f'Z_POW q{a} 0.25');add(i,f'Z_POW q{c} 0.25');add(i,f'CX q{a} q{c}');add(i,f'Z_POW q{c} 1.75');add(i,f'CX q{a} q{c}')
for i,a,c,u in j['corrections']:
 if c!=-1:
  if u&1:add(i,f'CZ q{a} q{c}')
 elif a!=-1:
  if u==2:add(i,f'Z q{a}')
  elif u in (1,3):add(i,f'Z_POW q{a} {u/2}')
 elif u==2:add(i,'NEG')
 elif u in (1,3):
  # S(q) S(not q) gives global i, or its conjugate. No qubit allocation.
  add(i,f'Z_POW q0 {u/2}');add(i,'X q0');add(i,f'Z_POW q0 {u/2}');add(i,'X q0')
remove={28357,28358,28359,28362};assert all(ops[i].code==b.C_ZPOW for i in remove)
lines=[]
for i,o in enumerate(ops):
 lines.extend(ins.get(i,[]))
 if i not in remove:lines.append(o.text)
b.write_kmx('inv_three.kmx',head,lines);c=kickmix.Circuit(Path('inv_three.kmx').read_text());c.to_file('inv_three.kmb');c=kickmix.Circuit.from_file('inv_three.kmb');buf=io.BytesIO();c.to_file(buf,format='kmb');Path('inv_three.kmb').write_bytes(buf.getvalue());print('emitted',len(ops),len(lines),'qubits',c.num_qubits,'added',sum(map(len,ins.values())),flush=True)
