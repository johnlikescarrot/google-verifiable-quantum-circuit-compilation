"""Stdlib-only all-input ANF audit of the candidate's six literal phase units."""
import argparse
import functools
import hashlib
import json
import re
from pathlib import Path

Z=frozenset();O=frozenset([0])


@functools.lru_cache(maxsize=40000)
def product(a,b):
    if not a or not b:return Z
    if a==b:return a
    if a==O:return b
    if b==O:return a
    result=set()
    for x in a:
        for y in b:
            t=x|y
            if t in result:result.remove(t)
            else:result.add(t)
    return frozenset(result)


def gf_mul(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1
        if a&64:a^=0x43
        b>>=1
    return r


def gf_inverse(a):
    r=1
    for _ in range(62):r=gf_mul(r,a)
    return r


def prove(text,row):
    product.cache_clear()
    size=row['quantum_inputs'];count=max(map(int,re.findall(r'\bq([0-9]+)\b',text)))+1
    n=count
    def fresh():
        nonlocal n
        n+=1;return frozenset([1<<n])
    q=[frozenset([1<<(i+1)])for i in range(count)];b={};phase=Z;stack=[O]
    inverse='inverse6' in row['name']
    for i in range(size,count):q[i]=Z
    if not inverse:
        for i in range(size):q[i]^=O
    initial=q.copy();masks=[fresh()for _ in range(row['classical_inputs'])]
    for i,value in enumerate(masks):b[i]=value
    def get(token):
        at=int(token[1:])
        if token[0]=='q':return q[at]
        if at not in b:b[at]=fresh()
        return b[at]
    def put(token,value):
        at=int(token[1:])
        if token[0]=='q':q[at]=value
        else:b[at]=value
    hmrs=0
    for raw in text.splitlines():
        t=raw.split();op=t[0]
        if op=='INFO_TAG':continue
        if op=='PUSH_CONDITION':stack.append(product(stack[-1],get(t[-1])));continue
        if op=='POP_CONDITION':assert len(stack)>1;stack.pop();continue
        condition=stack[-1]
        if 'if' in t:
            at=t.index('if');condition=product(condition,get(t[at+1]));t=t[:at]
        if op in ['X','BIT_INVERT']:put(t[1],get(t[1])^condition)
        elif op in ['BIT_STORE0','BIT_STORE1']:
            put(t[1],product(O^condition,get(t[1]))^(condition if op=='BIT_STORE1'else Z))
        elif op=='CX':put(t[2],get(t[2])^product(condition,get(t[1])))
        elif op=='CCX':put(t[3],get(t[3])^product(condition,product(get(t[1]),get(t[2]))))
        elif op in ['SWAP','CSWAP']:
            if op=='CSWAP':condition=product(condition,get(t[1]));left,right=t[2:4]
            else:left,right=t[1:3]
            delta=product(condition,get(left)^get(right));put(left,get(left)^delta);put(right,get(right)^delta)
        elif op=='HMR':
            outcome=fresh();phase^=product(condition,product(outcome,get(t[1])))
            put(t[1],product(O^condition,get(t[1])))
            put(t[2],product(condition,outcome)^product(O^condition,get(t[2])));hmrs+=1
        elif op=='R':
            assert not product(condition,get(t[1])),'reset would discard nonzero value'
            put(t[1],product(O^condition,get(t[1])))
        elif op in ['Z','CZ','CCZ','NEG']:
            term=condition
            for token in t[1:]:term=product(term,get(token))
            phase^=term
        else:raise AssertionError(('unsupported instruction',raw))
    assert len(stack)==1 and q==initial,'data/scratch mismatch'
    assert all(b[i]==value for i,value in enumerate(masks)),'input mask mismatch'
    expected=Z
    if inverse:
        for j,mask in enumerate(masks):
            truth=[(gf_inverse(x)>>j)&1 for x in range(64)]
            for bit in range(6):
                for index in range(64):
                    if index>>bit&1:truth[index]^=truth[index^(1<<bit)]
            polynomial=Z
            for index,value in enumerate(truth):
                if value:
                    monomial=O
                    for i in range(6):
                        if index>>i&1:monomial=product(monomial,initial[i])
                    polynomial^=monomial
            expected^=product(mask,polynomial)
    else:
        expected=masks[0]
        for value in initial[:size]:expected=product(expected,O^value)
    assert phase==expected,('phase mismatch',len(phase^expected))
    assert hmrs==row['HMR_outcomes']
    return dict(name=row['name'],status='EXACT_LITERAL_ALL_INPUTS_ALL_PRIVATE_OUTCOMES',HMRs=hmrs,phase_terms=len(phase))


def main():
    ap=argparse.ArgumentParser(__doc__);ap.add_argument('--directory',type=Path,required=True)
    args=ap.parse_args();manifest=json.loads((args.directory/'COMPONENT_COMPOSITION.json').read_text());rows=[]
    for row in manifest['rows']:
        raw=(args.directory/(row['name']+'.kmx')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['literal_sha256']
        rows.append(prove(raw.decode(),row));print(json.dumps(rows[-1]),flush=True)
    controls=[]
    for name,op in [('new_inverse6_phase','CCX'),('guarded_zero12_phase','CZ')]:
        row=next(r for r in manifest['rows']if r['name']==name)
        lines=(args.directory/(name+'.kmx')).read_text().splitlines()
        victim=next(i for i,line in enumerate(lines)if line.split()[0]==op)
        lines[victim]='INFO_TAG "fault_deleted_gate"'
        try:prove('\n'.join(lines)+'\n',row)
        except AssertionError as error:controls.append(dict(name=name,rejected=True,reason=str(error)))
        else:raise AssertionError(('fault accepted',name))
    result=dict(status='PASS_PORTABLE_CANDIDATE_PHASE_LITERAL_AUDIT',rows=rows,controls=controls,
                field6_modulus='0x43',proof='Exact Boolean ANF; all source and input-mask variables formal; each private HMR outcome formal with uniform completion of inactive branches.')
    (args.directory/'PORTABLE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()
