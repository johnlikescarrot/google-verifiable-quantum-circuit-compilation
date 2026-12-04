# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Subset-DP for raw-root decode order over independently verified care plans."""
from pathlib import Path
import argparse,json,time
from loader64 import cb,serialize,NOTICE

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--certificate',type=Path,required=True);ap.add_argument('--retired',default='');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();data=json.loads(a.certificate.read_text());retired=list(map(int,a.retired.split(',')))if a.retired else[];original=cb.word_functions(range(64),6);outputs=[int(t,16)for i,t in enumerate(data['output_truths'])if i not in[13+s for s in retired]];dp={0:(0,[])};cache={};t0=time.monotonic()
 for mask in range(63):
  funcs=outputs+[original[i]for i in range(6)if mask>>i&1];book=cb.Codebook(funcs,64)
  for i in range(6):
   if mask>>i&1:continue
   p=book.represent(original[i],trials=32,seed=10000+mask*6+i)
   if p is None:continue
   p=book.improve_preserving_kernel(p,rounds=64,subspace_bits=8,seed=40000+mask*6+i);assert p.evaluate_functions(funcs,(1<<64)-1)==original[i]
   item=dict(before_mask=mask,bit=i,Toffolis=p.and_count,plan=serialize(p));cache[f'{mask}:{i}']=item
   if mask not in dp:continue
   value=(dp[mask][0]+p.and_count,dp[mask][1]+[item]);nextmask=mask|1<<i
   if nextmask not in dp or value[0]<dp[nextmask][0]:dp[nextmask]=value
  print(mask,dp.get(mask,(None,))[0],flush=True)
 result=dict(notice=NOTICE,status='EXACT_CARE_PLANS_SUBSET_DP_NOT_NATIVE',retired_slopes=retired,Toffolis=dp[63][0],steps=dp[63][1],all_transition_plans=cache,optimal_only_among_these_finite_plans=True,seconds=time.monotonic()-t0);a.out.write_text(json.dumps(result,indent=2)+'\n');print('BEST',result['Toffolis'],[r['bit']for r in result['steps']],flush=True)
if __name__=='__main__':main()
