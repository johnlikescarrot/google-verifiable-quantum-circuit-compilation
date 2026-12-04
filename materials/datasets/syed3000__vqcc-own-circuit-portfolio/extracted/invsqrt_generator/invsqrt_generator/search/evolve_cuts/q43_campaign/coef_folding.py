"""Count additional primitive simplifications implied by the even-D constraint in physical Q43 blocks."""
import json
from fractions import Fraction
from functools import cache
from coef_ports import HERE,scan
from influence import ONE,ZERO,prod


def guards(lines):
    res={};flags={};stack=[ONE];next_hmr=0
    for i,line in enumerate(lines,1):
        op=scan.parse_line(line)
        if not op:continue
        cm=stack[-1] if op.cond is None else prod(stack[-1],flags.get(op.cond,ZERO));res[i]=(op,cm)
        if op.name=='PUSH_CONDITION':stack.append(cm)
        elif op.name=='POP_CONDITION':stack.pop()
        elif op.name in ('HMR','BIT_STORE1','BIT_STORE0','BIT_INVERT'):
            k=op.bs[0];old=flags.get(k,ZERO)
            if op.name=='HMR':new=frozenset([1<<next_hmr]);next_hmr+=1
            elif op.name=='BIT_STORE1':new=ONE
            elif op.name=='BIT_STORE0':new=ZERO
            else:new=old^ONE
            flags[k]=old^prod(cm,new^old)
    return res


@cache
def probability(cm):
    if not cm:return Fraction(0)
    v=0
    for t in cm:v|=t
    pins=[j for j in range(v.bit_length())if v>>j&1]
    mon=[sum(1<<i for i,j in enumerate(pins)if m>>j&1)for m in cm]
    return Fraction(sum(sum((x&m)==m for m in mon)&1 for x in range(1<<len(pins))),1<<len(pins))


def folds(ops,start,stop,zero_pin):
    q=[1<<(i+1)for i in range(43)]
    if zero_pin is not None:q[zero_pin]=0
    # Each new AND is a formal independent coordinate, with exact affine dependencies retained.
    atoms={};classical={};next_bit=44;folded={}
    def atom(k):
        nonlocal next_bit
        if k not in atoms:
            atoms[k]=1<<next_bit;next_bit+=1
        return atoms[k]
    def mul(a,b):
        if not a or not b:return 0
        if a==1 or a==b:return b
        if b==1:return a
        if a==b^1:return 0
        u,v=sorted((a&~1,b&~1))
        val=atom(('mul',u,v))
        if a&1:val^=b&~1
        if b&1:val^=a&~1
        return val^((a&1)&b)
    for i in range(start,stop+1):
        if i not in ops:continue
        o,cm=ops[i];w=o.qs;t=o.name
        if not cm:continue
        if cm==ONE:g=1
        else:g=classical.setdefault(cm,atom(('guard',cm)))
        if t=='X':q[w[0]]^=g
        elif t=='CX':q[w[1]]^=mul(g,q[w[0]])
        elif t in ('CCX','CSWAP'):
            a=q[w[0]];b=q[w[1]] if t=='CCX' else q[w[1]]^q[w[2]]
            if (a&~1)==0 or (b&~1)==0 or (a&~1)==(b&~1):folded[i]=probability(cm)
            d=mul(g,mul(a,b));q[w[2]]^=d
            if t=='CSWAP':q[w[1]]^=d
        elif t=='SWAP':
            d=mul(g,q[w[0]]^q[w[1]]);q[w[0]]^=d;q[w[1]]^=d
        elif t=='HMR':q[w[0]]=mul(g^1,q[w[0]])
        elif t=='CCZ':
            vals=[q[k]&~1 for k in w]
            if 0 in vals or len(set(vals))<3:folded[i]=probability(cm)
    return folded


if __name__=='__main__':
    ops=guards(scan.SRC.read_text().splitlines());out=[]
    for start,end,w in [(3586,5156,21),(25471,29480,16)]:
        original=folds(ops,start,end,None);fixed=folds(ops,start,end,w)
        new=sorted(set(fixed)-set(original));loss=sorted(set(original)-set(fixed))
        val=sum((fixed[i] for i in new),Fraction(0))-sum((original[i]for i in loss),Fraction(0))
        out.append(dict(start=start,end=end,wire=w,gain=str(val),conditional_price='exact original HMR distribution',new=[[i,ops[i][0].line,str(fixed[i])]for i in new],lost=loss))
        print(start,end,w,'differential folded Toffolis',val,'gates',new,'lost',loss,flush=True)
    (HERE/'coef_folding.json').write_text(json.dumps(out,indent=2)+'\n')
