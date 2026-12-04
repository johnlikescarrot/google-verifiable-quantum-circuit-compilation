# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Small gate-free allocation/static-T counter for endpoint-window handoff.
Call the real emitter with CountingBuilder after configuring its imports.
This is only a resource census; it does not prove emitted values or phases.
"""
from collections import Counter
from pathlib import Path
import traceback,json,time
import kickmix as km

class CountingBuilder:
 def __init__(self,ceiling=1024):
  self.b=km.CircuitBuilder();self.b.set_max_qubits(ceiling)
  self.T=0;self.Q=0;self.depth=0;self.owners={};self.stages=[];self.peaks=[]
  self.counts=Counter();self.last_T=0;self.last_stage_peak=0;self.label='entry';self.start=time.monotonic()
 def __getattr__(self,name):
  if name in ('num_allocated_qubits','num_free_qubits','max_qubits','alloc_bits','create_classical_register','set_max_qubits'):
   return getattr(self.b,name)
  if name in ('x','cx','cz','z','swap','hmr','bit_store','reset','info_tag'):
   return lambda *a,**kw:None
  raise AttributeError(name)
 def _track(self,words,owner):
  for q in words:self.owners[q.id]=owner
  live=self.b.num_allocated_qubits;self.last_stage_peak=max(self.last_stage_peak,live)
  if live>self.Q:
   self.Q=live;self.peaks.append(dict(Q=live,T=self.T,stage=self.label,allocation=len(words),owner=owner,owners=dict(Counter(self.owners.values()))))
  return words
 def alloc_qubits(self,n):
  stack=traceback.extract_stack(limit=5)[:-1]
  owner=' > '.join(f'{Path(f.filename).name}:{f.name}:{f.lineno}' for f in stack[-3:])
  return self._track(self.b.alloc_qubits(n),owner)
 def create_quantum_register(self,n,name):return self._track(self.b.create_quantum_register(n,name),f'input:{name}')
 def free(self,values):
  seq=list(values) if isinstance(values,(km.array,list,tuple)) else [values]
  for q in seq:
   if isinstance(q,km.q):self.owners.pop(q.id)
  self.b.free(values)
 def push_condition(self,*args):self.depth+=1
 def pop_condition(self):self.depth-=1;assert self.depth>=0
 def _gate(self,name,*args):
  arrays=[a for a in args if isinstance(a,(km.array,list,tuple))]
  n=len(arrays[0]) if arrays else 1
  assert all(len(a)==n for a in arrays)
  self.counts[name]+=n
  for i in range(n):
   row=[a[i] if isinstance(a,(km.array,list,tuple)) else a for a in args]
   if name in ('ccx','ccz','init_and') and all(isinstance(q,km.q) for q in row):self.T+=1
   if name=='cswap' and isinstance(row[0],km.q):self.T+=1
 def ccx(self,*args):self._gate('ccx',*args)
 def ccz(self,*args):self._gate('ccz',*args)
 def cswap(self,*args):self._gate('cswap',*args)
 def init_and(self,*args):self._gate('init_and',*args)
 def del_and(self,*args):self._gate('del_and',*args)
 def stage(self,label):
  row=dict(stage=label,live_Q=self.b.num_allocated_qubits,peak_Q=self.last_stage_peak,T=self.T,delta_T=self.T-self.last_T,seconds=time.monotonic()-self.start)
  self.stages.append(row);self.last_T=self.T;self.label=label;self.last_stage_peak=self.b.num_allocated_qubits
  return row
 def report(self):
  assert self.depth==0
  return dict(classification='ALLOCATION_AND_STATIC_T_ONLY_NO_VALUE_PHASE_PROOF',Q=self.Q,T=self.T,live_Q=self.b.num_allocated_qubits,stages=self.stages,peak_events=self.peaks,gate_counts=dict(self.counts))
