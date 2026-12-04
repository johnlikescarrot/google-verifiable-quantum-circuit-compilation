# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""One rolling flag for a repeated pair, including both true terminals."""
from pathlib import Path
import json,random,time
import reopen_partial_repeated_key as K
from coherent_border import toggle_zero
from zero_erasure import erase
from quantum_reciprocal import bit_matrix
import numpy as np
Seam=K.Seam;km=K.km

def prefix(b,N,D,Z,previous,first=False):
    if first:f=previous
    else:
        erase(b,D,previous);b.free(previous);f=b.alloc_qubits(1)
    toggle_zero(b,N,f[0]);b.ccx(f[0],D,N)
    division=Seam.S.divide_pair_prefix(b,N,D,Z);b.cx(D[12:],Z[:12])
    inverse=Seam.Div.A.inverse_deferred(b,Z)
    b.cx(f[0],D[0]);toggle_zero(b,Z,f[0])
    return dict(flag=f,division=division,inverse=inverse,first=first)

def closing(b,N,D,Z,record,next_words=(),next_inputs=()):
    f=record['flag'];toggle_zero(b,Z,f[0]);b.cx(f[0],D[0])
    Seam.Div.A.inverse_closed(b,Z);Seam.Div.A.repay_source_masks(b,Z,record['inverse'])
    b.cx(D[12:],Z[:12]);Seam.closing(b,N,D,Z,record['division'],next_words,next_inputs)
    b.ccx(f[0],D,N);erase(b,N,f)
    if record['first']:previous=f
    else:
        b.free(f);previous=b.alloc_qubits(1);toggle_zero(b,D,previous[0])
    return previous

def main():
    rng=random.Random(20261114251);started=time.monotonic();rows=[]
    for first in (False,True):
        b=km.CircuitBuilder();words=[b.create_quantum_register(24,n) for n in ('N','D','Z')]
        prev=b.alloc_qubits(1);probe=b.create_classical_register(73,'carry_heads_tail_probe')
        rec=prefix(b,*words,prev,first);b.cz(probe,km.array([q for w in words for q in w]+list(rec['flag'])))
        restored=closing(b,*words,rec);circ=b.finish_circuit()
        data=[];outputs=[];profiles=[]
        for profile in ('active','first_terminal','second_terminal','old_odd_terminal','first_active_D_zero'):
            if first and profile=='old_odd_terminal':continue
            if not first and profile=='first_active_D_zero':continue
            for _ in range(192):
                n=rng.randrange(1,1<<24);d=rng.randrange(1,1<<24);z=rng.randrange(1<<24)
                if profile=='first_terminal':n=z=0
                if profile=='old_odd_terminal':d=z=0
                if profile=='first_active_D_zero':d=0;z=rng.randrange(1,1<<24)
                c=n or d;h0=Seam.Ar.mul24(d,Seam.Ar.inverse24(c))
                if profile=='second_terminal':z=Seam.Ar.mul24(Seam.Ar.mul24(c,c),h0>>12)
                h1=Seam.Ar.inverse24(Seam.Ar.mul24(z,Seam.Ar.mul24(Seam.Ar.inverse24(c),Seam.Ar.inverse24(c)))^(h0>>12))
                if profile=='active' and (not h0 or not h1):continue
                h0^=int(n==0);flag=int(n==0)^int(h1==0)
                data.append([n,d,z,0 if first else int(d==0)]);outputs.append([c,h0,h1,flag]);profiles.append(profile)
        data=np.array(data,dtype=np.int64);masks=np.array([[rng.randrange(1<<24) for _ in range(3)]+[rng.randrange(2)] for _ in data],dtype=np.int64)
        expected=np.array([sum((v&int(m)).bit_count() for v,m in zip(out,mask))&1 for out,mask in zip(outputs,masks)],dtype=bool)
        for seed in (20261114251,20261114252):
            sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
            for j,w in enumerate(words):sim.write_across_shots(w,bit_matrix(data[:,j],24))
            sim.write_across_shots(prev,bit_matrix(data[:,3],1))
            for j in range(3):sim.write_across_shots(probe[24*j:24*j+24],bit_matrix(masks[:,j],24))
            sim.write_across_shots(probe[72:],bit_matrix(masks[:,3],1));sim.do(circ)
            for j,w in enumerate(words):assert np.array_equal(sim.read_across_shots(w),bit_matrix(data[:,j],24))
            assert np.array_equal(sim.read_across_shots(restored),bit_matrix(data[:,3],1))
            owned=set([q for w in words for q in w]+list(restored))
            assert not sim.read_across_shots([km.q(i) for i in range(circ.num_qubits) if km.q(i) not in owned]).any()
            assert np.array_equal(sim.read_phase_flipped_across_shots(),expected)
        total=circ.operation_statistics().num_toffoli_like
        assert total==1401+(139 if first else 184),(first,total)
        rows.append(dict(first_boundary=first,T=total,Q=circ.num_qubits,controller_static_T=total-1401,
            controller_mean_T=128 if first else 162,cases=len(data),seeds=2,value_phase_errors=0,
            profiles={p:profiles.count(p) for p in set(profiles)}))
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_LATE_PAIR_ROLLING_CONTROLLER',
        rows=rows,domain='At first boundary PreviousTail=0, independent ofD. Later PreviousTail=[D=0]. (N,D)notbothzero; active admitted heads or genuine terminal jets.',
        output='C=N ifNnonzero elseD; H0=D/C+[N=0]; H1=inv0(Z/C²+(D/C)_hi); nextTail=[N=0]xor[H1=0].',
        limitations=['Local/controller/return component only; fresh terminal polynomial padding and complete key are separate.','Nonterminal zero pivots remain excluded as in the incumbent policy.'],seconds=time.monotonic()-started)
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
