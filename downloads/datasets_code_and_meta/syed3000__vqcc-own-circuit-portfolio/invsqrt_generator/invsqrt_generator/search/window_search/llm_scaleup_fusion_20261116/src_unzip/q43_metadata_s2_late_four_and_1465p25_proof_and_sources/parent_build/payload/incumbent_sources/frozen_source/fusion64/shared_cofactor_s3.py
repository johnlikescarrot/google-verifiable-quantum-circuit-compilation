# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact common-product factor search for the measured slope3 cofactor pair."""
from pathlib import Path
import argparse,json
from loader64 import cb,serialize,NOTICE
from native_loader64 import plan

def matrix(p):
 rows=[0]*p.width
 for i,j in p.edges:rows[i]^=1<<j;rows[j]^=1<<i
 return rows
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();d=json.loads(a.source.read_text());p=plan(d['base_plan']);q=plan(d['difference_plan']);pm=matrix(p);qm=matrix(q);n=p.width
 for left in range(1,1<<n):
  for right in range(left+1,1<<n):
   h=[(right if left>>i&1 else 0)^(left if right>>i&1 else 0)for i in range(n)]
   if len(cb.BinarySpan([x^y for x,y in zip(pm,h)]).pivots)>2:continue
   if len(cb.BinarySpan([x^y for x,y in zip(qm,h)]).pivots)>4:continue
   hedges={(i,j)for i in range(n)for j in range(i+1,n)if h[i]>>j&1};hl=left&right
   hp=cb.factor_polynomial(n,False,hl,hedges)
   pp=cb.factor_polynomial(n,p.constant,p.linear^hl,set(p.edges)^hedges);qq=cb.factor_polynomial(n,q.constant,q.linear^hl,set(q.edges)^hedges)
   assert hp.and_count+pp.and_count+qq.and_count+1<=5
   out=dict(d,status='EXACT_SHARED_PRODUCT_COFACTOR_CERTIFICATE_NOT_NATIVE',Toffolis=hp.and_count+pp.and_count+qq.and_count+1,shared_plan=serialize(hp),base_without_shared=serialize(pp),difference_without_shared=serialize(qq));a.out.write_text(json.dumps(out,indent=2)+'\n');print('FOUND',out['Toffolis'],left,right);return
 print('NO_SHARED_PRODUCT_FOR_THIS_POLYNOMIAL_COMPLETION')
if __name__=='__main__':main()
