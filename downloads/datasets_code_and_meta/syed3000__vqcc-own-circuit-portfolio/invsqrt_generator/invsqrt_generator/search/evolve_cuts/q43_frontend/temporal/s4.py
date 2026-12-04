"""Synthesize carry-oracle signs from S/Z/CZ values at distinct physical cuts."""
from pathlib import Path
import sys,itertools,json
from functools import reduce
from operator import xor
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];KIT=ROOT/'fusion3_reduced_anchor/kit_release/kit/pro5_src'
sys.path[:0]=[str(KIT),str(KIT/'own'),str(ROOT/'fusion43_cuts')]
from free_phase_scan import samples,parse_kmx
from phase_windows import Packed,outer_frames
from transport import Span
BASE=ROOT/'fusion43_cuts/phase_agent/invsqrt.kmx';OPS=parse_kmx(BASE)
FR,DEPTH=outer_frames(OPS)
PART=[z for z in FR if 26100<=z[0]<29000]
def points(span=450):
 cuts={}
 for s,e,c in PART:
  tail=[i for i in range(e,min(len(OPS),e+span)) if not DEPTH[i] and OPS[i-1].name in ('CCX','CSWAP','HMR','POP_CONDITION')]
  cuts[s]=sorted(set([s,e]+tail))
 return cuts

def record(cuts,n,seed):
 rows={i for vv in cuts.values() for i in vv};reg={};g={};sg={};end={e:s for s,e,c in PART}
 p=Packed(samples(n,seed),seed)
 for i,o in enumerate(OPS):
  if i in rows:reg[i]=tuple(p.q)
  if i in cuts:g[i]=p.c[o.cond];sg[i]=p.sign
  if i in end:sg[end[i]]^=p.sign
  if i>max(rows):break
  p.step(o)
 return reg,g,sg
def attempt(s,cs,reg,g,target,limit):
    A=Span();P=Span();original=[];seen={};affine={};sq={}
    def each(v):
        while v:
            a=v&-v;yield a.bit_length()-1;v^=a
    def addS(v,label):
        if v in affine:return
        affine[v]=True
        rem,tag=A.reduce(v)
        if rem:
            original.append((v,label));A.add(v,label);return
        parity=0;carry=0;rl=[]
        for j in each(tag):
            vv,ll=original[j];carry^=parity&vv;parity^=vv;rl.append(ll)
        assert parity==v
        if carry:
            P.add(carry,('REL',label,rl))
    P.add(g,('NEG',cs[0]));A.add(g,(cs[0],-1));original.append((g,(cs[0],-1)));affine[g]=True
    for at in cs:
        q=[v&g for v in reg[at]]
        sel=[j for j,v in enumerate(q) if v]
        for j in sel:
            v=q[j]
            if v not in seen:seen[v]=True;P.add(v,('Z',at,j))
            addS(v,(at,j))
        for a,b in itertools.combinations(sel,2):
            v=q[a]&q[b]
            if v and v not in seen:seen[v]=True;P.add(v,('CZ',at,a,b))
        sol=P.labels_for(target)
        if sol is not None:
            return sol,at,len(P.labels)
        if len(P.labels)>limit:break
    return None,at,len(P.labels)
def validate(s,terms,r,g,t):
    val=0
    for op,*arg in terms:
        if op=='NEG':val^=g
        elif op=='Z':a,j=arg;val^=r[a][j]&g
        elif op=='CZ':a,j,k=arg;val^=r[a][j]&r[a][k]&g
        else:
            out,olds=arg;parity=0;carry=0
            for a,j in olds:
                w=g if j<0 else r[a][j]&g;carry^=w&parity;parity^=w
            aa,jj=out
            if parity!=(g if jj<0 else r[aa][jj]&g):return False
            val^=carry
    return val==t
if __name__=='__main__':
 cuts=points();Q,G,T=record(cuts,10560,19001);wins=[]
 for s,e,c in PART:
  if Q[s]!=Q[e]:continue
  sol,at,n=attempt(s,cuts[s],Q,G[s],T[s],3200)
  if sol is not None:
   print(s,e,c,at,n,len(sol),sum(z[0]=='REL' for z in sol),flush=True)
   wins.append(dict(start=s,end=e,paid=c,terms=sol))
 del Q,G,T
 if wins:
  Q,G,T=record(cuts,38912,41323)
  wins=[z for z in wins if validate(z['start'],z['terms'],Q,G[z['start']],T[z['start']])]
 print('validated',[(z['start'],z['paid']) for z in wins],flush=True)
 (HERE/'solutions.json').write_text(json.dumps(wins))
