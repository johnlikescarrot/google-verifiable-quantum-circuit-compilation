# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Width-bounded exact phase cleanup using live outputs and an own helper prefix."""
import json,time,hashlib
from pathlib import Path
from loader64 import cb,serialize,NOTICE,FULL
HERE=Path(__file__).resolve().parent

def main():
 start=time.monotonic();table=json.loads((HERE/'q43/second_cap19.json').read_text());indices=[i for i in range(18)if i not in(13,14)];outputs=[int(table['output_truths'][i],16)for i in indices];bank=json.loads((HERE/'universal6_bank.json').read_text());raw=cb.word_functions(range(64),6);helpers=[int(g['truth'],16)for g in bank['gates']];nodes=0;memo=set();budget=18;initialrank=len(cb.Codebook(raw+outputs,64).span.pivots);assert initialrank==64
 def search(mask,h):
  nonlocal nodes
  nodes+=1
  if not mask:return []
  if(mask,h)in memo:return None
  live=[i for i in range(len(outputs))if mask>>i&1];fixed=raw+helpers[:h];choices=[]
  for i in live:
   rest=[j for j in live if j!=i];functions=fixed+[outputs[j]for j in rest];book=cb.Codebook(functions,64);expr=book.span.solve(outputs[i])
   if expr is not None:choices.append((i,rest,book.decode_expression(expr)))
  for i,rest,p in choices:
   tail=search(mask^(1<<i),h)
   if tail is not None:return [dict(kind='erase_output',output_index=i,helper_count=h,remaining_outputs=rest,plan=serialize(p))]+tail
  if h<6 and len(live)+h<budget:
   tail=search(mask,h+1)
   if tail is not None:return [dict(kind='make_helper',helper_index=h,live_outputs=live,plan=bank['gates'][h]['plan'])]+tail
  memo.add((mask,h));return None
 steps=search((1<<len(outputs))-1,0);report=dict(notice=NOTICE,status='EXACT_WIDTH_BOUNDED_ERASURE_CERTIFICATE'if steps is not None else'NO_ORDER_FOR_THIS_BANK_PREFIX',Toffolis=sum(s['kind']=='make_helper'for s in steps)if steps else None,output_indices=indices,initial_phase_rank=initialrank,output_helper_owner_cap=budget,steps=steps,nodes=nodes,seconds=time.monotonic()-start,native_built=False,loader_table_sha256=table['table_sha256'])
 (HERE/'cleanup_bank6_interleave.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items()if k!='steps'},flush=True)
if __name__=='__main__':main()
