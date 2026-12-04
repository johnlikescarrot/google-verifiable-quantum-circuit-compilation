"""Structurally certified terminal HMR retiming, with source boundary map."""
import re

def transform(ls):
    depth=[0]
    for l in ls:depth.append(depth[-1]+int(l.startswith('PUSH_CONDITION'))-int(l=='POP_CONDITION'))
    barrier=[23]*62;targets=[[] for _ in range(62)];records=[]
    for n,l in enumerate(ls,1):
        ps=l.split();op=ps[0];ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
        if op=='HMR' and depth[n]==0 and 'if' not in ps:
            q=ids[0];point=barrier[q]
            while point<n and depth[point]:point+=1
            if point<n-1:
                records.append(dict(line=n,wire=q,bit=int(ps[2][1:]),insert_after=point,writes=[i for i in targets[q] if point<i<n]))
        for q in ids:
            if op in ('X','CX','CCX') and q==ids[-1]:targets[q].append(n)
            else:barrier[q]=n;targets[q]=[]
    maxbit=max(int(b) for l in ls for b in re.findall(r'\bb(\d+)\b',l));insert={};replace={};saved=[]
    for j,r in enumerate(records):
        q=r['wire'];fresh=maxbit+1+j;r['fresh']=fresh
        actual=[]
        for i in range(r['insert_after']+1,r['line']):
            ps=ls[i-1].split();ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
            if q in ids:
                assert ps[0] in ('X','CX','CCX') and ids[-1]==q,(r,i,ls[i-1])
                actual.append(i)
        assert actual==r['writes']
        insert.setdefault(r['insert_after'],[]).append(f'HMR q{q} b{fresh}')
        assert r['line'] not in replace
        replace[r['line']]=[f'BIT_STORE0 b{r["bit"]}',f'BIT_INVERT b{r["bit"]} if b{fresh}']
        for i in actual:
            ps=ls[i-1].split();op=ps[0];ids=[t for t in ps if re.fullmatch(r'q\d+',t)]
            phase=' '.join([dict(X='NEG',CX='Z',CCX='CZ')[op]]+ids[:-1])
            if 'if' in ps:phase+=' '+' '.join(ps[ps.index('if'):])
            assert i not in replace
            replace[i]=[f'PUSH_CONDITION if b{fresh}',phase,'POP_CONDITION']
            if op=='CCX':saved.append(i)
    out=[];mapping={0:0}
    for n,l in enumerate(ls,1):
        out.extend(replace.get(n,[l]));out.extend(insert.get(n,[]));mapping[n]=len(out)
    return out,mapping,dict(records=records,removed_ccx=saved)
