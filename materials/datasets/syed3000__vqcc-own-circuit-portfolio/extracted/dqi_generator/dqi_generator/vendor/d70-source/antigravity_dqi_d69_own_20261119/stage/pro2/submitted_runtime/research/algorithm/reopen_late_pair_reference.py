# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full15 repeated pairs, true-terminal rolling invariant and fresh padding."""
from pathlib import Path
from contextlib import contextmanager
import json,random,time
import reopen_partial_repeated_reference as R
K,A,F=R.K,R.A,R.F

def specification(g):
    assert 7<=g<=15
    groups=[('single',i) for i in range(3)]+[('pair',i) for i in range(3,3+g)]+[('single',i) for i in range(3+g,33-g)]
    slots=[i for kind,i in groups for _ in range(2 if kind=='pair' else 1)]
    U=[0,0,1]
    for i in slots:U=A.product(U,[K.q_constant(i),1,1])
    return dict(g=g,groups=groups,slots=slots,U=U,pad_node=33-g,stop_pairs=3+2*g)

@contextmanager
def setup(spec):
    old=R.GROUPS,R.SLOTS,R.U,R.QPAD
    R.GROUPS,R.SLOTS,R.U,R.QPAD=spec['groups'],spec['slots'],spec['U'],[K.q_constant(spec['pad_node']),1,1]
    try:yield
    finally:R.GROUPS,R.SLOTS,R.U,R.QPAD=old

def padding_place(spec,slot):
    return 40+slot if 18<=slot<spec['stop_pairs'] and slot%2==0 else spec['slots'][slot]

def shape(spec,slot):
    p=[0,1] if slot%2==0 else [K.q_constant(spec['pad_node']),1,1]
    for later in range(slot+2,33,2):p=A.product(p,[K.q_constant(padding_place(spec,later)),1,1])
    assert len(p)==34-slot
    return p

def finite(raw,spec):
    heads=[];carry=(1,0);offset=0;prev=0;rows=[]
    for kind,node in spec['groups']:
        slot=len(heads);u=tuple(raw[offset:offset+2]);offset+=2
        incoming=carry if slot>=3 else (1,0)
        n=K.kmul(incoming,u);d=incoming;z=None;h=0
        if kind=='pair':
            v=tuple(raw[offset:offset+2]);offset+=2
            for source in spec['slots'][:slot]:h^=F.invert(K.q_constant(source)^K.q_constant(node))
            z=K.kmul(K.kmul(incoming,incoming),K.kadd(v,K.kscale(u,h)))
        for j,head in enumerate(heads):n,d,z,h=R.prefix_query(n,d,z,h,head,spec['slots'][j],node)
        firstzero=int(n==(0,0));zeroD=int(d==(0,0))
        if slot==17:assert prev==0
        if slot>17:assert prev==zeroD,('previous_tail',slot,prev,n,d)
        if firstzero and slot<17:return None,dict(slot=slot,kind='early_first_zero')
        if firstzero:n,d_selected=d,n
        else:d_selected=d
        assert n!=(0,0)
        ni=K.kinv(n);H0=K.kmul(d_selected,ni)
        if kind=='pair':
            assert h==0
            second=K.kadd(K.kmul(z,K.kmul(ni,ni)),(H0[1],0));secondzero=int(second==(0,0))
            if secondzero and slot<17:return None,dict(slot=slot+1,kind='early_second_zero')
            H1=(0,0) if secondzero else K.kinv(second)
            if slot>=17:prev=firstzero^secondzero
            heads.extend(([H0[0]^F.mul(2*node,H0[1]),H0[1]],[H1[0]^F.mul(2*node,H1[1]),H1[1]]))
            rows.append(dict(slot=slot,first_zero=firstzero,second_zero=secondzero,previous=zeroD,outgoing=prev))
        else:
            heads.append([H0[0]^F.mul(2*node,H0[1]),H0[1]])
            if slot>=17:prev=firstzero
        carry=n if len(heads)>3 else (1,0)
    return dict(heads=heads,carry=carry,tail=prev,rows=rows),None

def complete(raw,fin,spec):
    ca,cb=fin['carry'];axis=int(ca==0)^int(cb==0)
    if axis:ca^=cb;cb^=F.mul(2,ca)
    triples=[]
    for endpoint,scale in enumerate((ca,cb)):
        h=0
        for node in spec['slots']:h^=F.invert(K.q_constant(node)) if endpoint==0 else 1
        u,v=raw[66+2*endpoint:68+2*endpoint]
        triple=(F.mul(scale,u),scale,F.mul(F.mul(scale,scale),v^F.mul(h,u)))
        for head,node in zip(fin['heads'],spec['slots']):
            triple,h=K.query(triple,head if endpoint==0 else head[::-1],K.q_constant(node) if endpoint==0 else 1,1,h)
        assert h==0;triples.append(triple)
    invpad=F.invert(K.q_constant(spec['pad_node']))
    pair=K.endpoint_pair(triples,(invpad,invpad,1))
    n,d=A.trim(pair['N']),A.trim(pair['D']);selected=[];active_units=0
    for slot in reversed(range(33)):
        node=spec['slots'][slot];head=fin['heads'][slot]
        sourcezero=R.keval(d,node)==(0,0)
        usefresh=sourcezero and padding_place(spec,slot)!=node
        if sourcezero:
            assert head==[0,0] and d==[0],('nonterminal_source_zero',slot,head,d)
            if usefresh:
                want=[F.mul(n[-1],c) for c in shape(spec,slot)]
                assert n==want,('terminal_shape',slot,n,want)
                selected.append(slot)
        else:active_units+=1
        pnode=padding_place(spec,slot) if usefresh else node
        n,d=d,A.add(A.product(head,d),A.product([K.q_constant(pnode),1,1],n))
    return n,d,selected,active_units,pair

def main():
    started=time.monotonic();rng=random.Random(20261114253);allrows=[]
    for g in (8,11,15):
        spec=specification(g);rows=[];checks=0
        with setup(spec):
            for w in range(17,36):
                for _ in range(4):
                    errors=[(x,rng.randrange(1,4096)) for x in rng.sample(range(1,4096),w)]
                    raw,_=R.geometry(K.syndromes(errors));fin,fail=finite(raw,spec);assert fail is None
                    n,d,selected,units,pair=complete(raw,fin,spec);checks+=units
                    assert len(d)==36
                    assert R.Poly.gcd(d,R.derivative(d))==[1]
                    for x,e in errors:
                        assert A.evaluate_polynomial(d,x)==0
                        slope=A.jet(d,x)[1];assert slope
                        value=F.mul(A.evaluate_polynomial(n,x),F.invert(slope))
                        assert value==F.mul(F.mul(e,x),A.evaluate_polynomial(spec['U'],x))
                    rows.append(dict(weight=w,tail=fin['tail'],selected_padding_folds=selected,late_pair_profiles=[r for r in fin['rows'] if r['slot']>=17],endpoint_order=pair['order']))
        allrows.append(dict(groups=g,cases=len(rows),unit_checks=checks,rows=rows))
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_LATE_PAIR_ROLLING_AND_FRESH_PADDING_ALGEBRA',
        variants=allrows,limitations=['Native terminal fold and full newkey remain separate.','Short exact algebra fixtures are not failure-probability estimates.'],seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],cases=sum(r['cases'] for r in allrows),seconds=report['seconds'])))

if __name__=='__main__':main()
