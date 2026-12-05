"""Move terminal X-basis measurements before target-only update tails."""
from pathlib import Path
import re, json, argparse
import kickmix as km

def main():
    p=argparse.ArgumentParser()
    p.add_argument('input_kmx')
    p.add_argument('output_kmb')
    args=p.parse_args()
    text=Path(args.input_kmx).read_text()
    ls=text.splitlines()
    # derive qubits
    qs=[int(t[1:]) for line in ls for t in line.split() if re.fullmatch(r'q\d+',t)]
    Q=max(qs)+1
    # leading declaration count
    decl=0
    for l in ls:
        if l.startswith('APPEND_TO_REGISTER ') or l.startswith('REGISTER '):
            decl+=1
        else:
            break
    depth=[0]
    for l in ls:depth.append(depth[-1]+int(l.startswith('PUSH_CONDITION'))-int(l=='POP_CONDITION'))
    barrier=[decl]*Q; targets=[[] for _ in range(Q)]; records=[]
    for n,l in enumerate(ls,1):
        ps=l.split(); op=ps[0]
        ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
        if op=='HMR' and depth[n]==0 and 'if' not in ps:
            q=ids[0]; point=barrier[q]
            while point<n and depth[point]: point+=1
            if point<n-1:
                writes=[i for i in targets[q] if point<i<n]
                records.append(dict(line=n,wire=q,bit=int(ps[2][1:]),insert_after=point,writes=writes))
        for q in ids:
            if op in ('X','CX','CCX') and q==ids[-1]:
                targets[q].append(n)
            else:
                if q < len(barrier):
                    barrier[q]=n; targets[q]=[]
    maxbit=max(int(b) for l in ls for b in re.findall(r'\bb(\d+)\b',l))
    insert={}; replace={}; saved=[]
    for j,r in enumerate(records):
        q=r['wire']; fresh=maxbit+1+j; r['fresh']=fresh
        actual=[]
        for i in range(r['insert_after']+1,r['line']):
            ps=ls[i-1].split(); ids=[int(t[1:]) for t in ps if re.fullmatch(r'q\d+',t)]
            if q in ids:
                assert ps[0] in ('X','CX','CCX') and ids[-1]==q,(r,i,ls[i-1])
                actual.append(i)
        assert actual==r['writes']
        insert.setdefault(r['insert_after'],[]).append(f'HMR q{q} b{fresh}')
        assert r['line'] not in replace
        replace[r['line']]=[f'BIT_STORE0 b{r["bit"]}',f'BIT_INVERT b{r["bit"]} if b{fresh}']
        for i in actual:
            ps=ls[i-1].split(); op=ps[0]; ids=[t for t in ps if re.fullmatch(r'q\d+',t)]
            phase=' '.join([dict(X='NEG',CX='Z',CCX='CZ')[op]]+ids[:-1])
            if 'if' in ps: phase+=' '+' '.join(ps[ps.index('if'):])
            assert i not in replace
            replace[i]=[f'PUSH_CONDITION if b{fresh}',phase,'POP_CONDITION']
            if op=='CCX': saved.append(dict(line=i,instruction=ls[i-1],depth=depth[i]))
    out=[]
    for n,l in enumerate(ls,1):
        out.extend(replace.get(n,[l])); out.extend(insert.get(n,[]))
    c=km.Circuit('\n'.join(out))
    Path(args.output_kmb).parent.mkdir(parents=True,exist_ok=True)
    c.to_file(args.output_kmb,format='kmb')
    # summary to stdout
    print(json.dumps(dict(input=args.input_kmx,output=args.output_kmb,records=len(records),removed_ccx=len(saved),qubits=c.num_qubits)))

if __name__=='__main__':
    main()
