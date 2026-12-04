"""Independent low-space inverse-root prototype, with no outer accumulator.

It computes the recovered derivative by signed additions on a doubled low
residual, phases an untruncated product, and erases all table data with shared
ANF phase repair. All three coefficient tables can change within the checked
register bounds; changed curvature uses a generic exact lookup. The high
rotation bill makes this a negative-cost research control.
"""
from pathlib import Path
from fractions import Fraction
import sys,json,math,hashlib,argparse
import kickmix as km

W=Path(__file__).resolve().parents[2];P=Path(__file__).resolve().parent
sys.path.insert(0,str(W/'refs/inv-cx/tools'))
import build_public_r3 as old
from lean_arithmetic import doubled_inner,folded_add
from lean_phase import scaled_phase
from compact_builder import CompactBuilder

def normalize(b):
    x=b.create_quantum_register(22,name='x');flags=b.alloc_qubits(4)
    f=[x[21]]+list(flags)
    bits=[x[21-m] for m in range(20)];b.x(km.array(bits));chain=b.alloc_qubits(19)
    b.init_and(bits[0],bits[1],chain[0])
    for m in range(1,19):b.init_and(chain[m-1],bits[m+1],chain[m])
    p={j:chain[4*j-2] for j in range(1,6)}
    b.cx(p[4],f[4]);b.cx(p[2],f[3]);b.cx(p[4],f[3])
    for j in range(1,6):b.cx(p[j],f[2])
    for m in reversed(range(1,19)):b.del_and(chain[m-1],bits[m+1],chain[m])
    b.del_and(bits[0],bits[1],chain[0]);b.free(chain);b.x(km.array(bits))
    for k,amount in [(4,16),(3,8),(2,4),(1,2)]:
        if amount==2:
            top=x[20:22];b.x(top);b.ccx(top[0],top[1],f[1]);b.x(top)
        for i in reversed(range(22-amount)):b.cswap(f[k],x[i],x[i+amount])
    b.x(x[21]);b.left_rotate(x[:21],1,control=x[21]);b.cx(x[21],x[0])
    return x,flags,f

def denormalize(b,x,flags,f):
    b.cx(x[21],x[0]);b.right_rotate(x[:21],1,control=x[21]);b.x(x[21])
    pending=None
    for k,amount in [(1,2),(2,4),(3,8),(4,16)]:
        for i in range(22-amount):b.cswap(f[k],x[i],x[i+amount])
        top=x[22-amount:22];m=b.alloc_bits(1)[0];b.hmr(f[k],m)
        if k==3:pending=m;continue
        if k==4:
            parity=m;b.cx(pending,parity);b.push_condition(parity)
            top16=list(reversed(x[6:22]));b.x(km.array(top16));anc=b.alloc_qubits(14)
            b.init_and(top16[0],top16[1],anc[0])
            for j in range(1,14):b.init_and(anc[j-1],top16[j+1],anc[j])
            b.push_condition(pending);b.z(anc[6]);b.pop_condition();b.cz(anc[13],top16[15])
            for j in reversed(range(1,14)):b.del_and(anc[j-1],top16[j+1],anc[j])
            b.del_and(top16[0],top16[1],anc[0]);b.free(anc);b.x(km.array(top16));b.pop_condition()
            b.x(parity);b.push_condition(parity);b.push_condition(pending)
            top8=x[14:22];b.x(top8);old._phase_all(b,list(top8));b.x(top8)
            b.pop_condition();b.pop_condition();b.free([pending,m])
        else:
            b.push_condition(m);b.x(top);old._phase_all(b,list(top));b.x(top);b.pop_condition();b.free(m)
    b.free(flags)

def build(table_path=None,refit_path=None,arithmetic_prefix=None,tail_scratch=None,
          transpose_prefix=None,coarse_bits=10,lookup_helpers=None,
          interpolated_curve_first=False,prebias_tail=3,
          suspended_address_bits=0,suspension_method='auto',packed_exponent=False,
          staged_intercept_control=False,quadratic_lookups=False,
          consuming_intercept_control=False,accumulated_outer_width=None,outer_max_qubits=57,outer_row_plan=None,outer_adder_family='borrowed'):
    assert 1<=coarse_bits<=16
    inner = doubled_inner
    add = folded_add
    if arithmetic_prefix is not None:
        from mixed_arithmetic import mixed_add, mixed_doubled_inner
        def inner(b, k, d, r, inverse=False):
            mixed_doubled_inner(b,k,d,r,inverse,gidney_prefix=arithmetic_prefix,
                                tail_scratch=tail_scratch,borrowed=list(x)+list(flags))
        def add(b,a,t,carry_in=None,subtract=False):
            mixed_add(b,a,t,carry_in,subtract,gidney_prefix=arithmetic_prefix,
                      tail_scratch=tail_scratch,borrowed=list(x)+list(flags))
    data=json.loads(Path(table_path or P/'model_data.json').read_text())
    refit=json.loads(Path(refit_path or P/'factored_phase_screen.json').read_text())
    accumulated_fit=None
    if accumulated_outer_width is not None:
        assert accumulated_outer_width==19 and packed_exponent and quadratic_lookups
        assert coarse_bits==10 and not consuming_intercept_control and not staged_intercept_control
        assert data['rows']==json.loads((P/'model_data.json').read_text())['rows'], 'The saved derivative-aided lookup is certified only for its original coefficient rows.'
        accumulated_fit=json.loads((P/f'cyclic_outer_w{accumulated_outer_width}_fit.json').read_text())
    intercept=[];initial=[];coarse=[];curvature=[];maximum_residual=0
    for row,fit in zip(data['rows'],refit['rows']):
        k=row['curvature'];r=row['derivative_base']
        increments=[(2*k+(1<<(s-1) if s else 0))>>s for s in range(7,-1,-1)]
        c=(r-sum(increments))//(1<<coarse_bits)
        residual=r-(c<<coarse_bits)
        maximum_residual=max(maximum_residual,residual)
        a=2*residual-sum(increments)
        if transpose_prefix is not None:
            a=2*residual
        assert 0<=k<256 and c>=0 and a>=0
        curvature.append(k);coarse.append(c);initial.append(a)
        intercept.append((row['intercept_high']<<19)+row['intercept_low']+37504+fit['intercept_delta'])
    residual_width=max(2,(2*maximum_residual).bit_length())
    coarse_width=max(1,max(coarse).bit_length())
    assert coarse_bits<residual_width
    b=CompactBuilder();x,flags,f=normalize(b)
    addr=km.array(list(x[14:21])+[x[21]])
    quadratic_programs=[]
    if quadratic_lookups:
        for name in ['curvature','initial','initial_b8','intercept0','intercept14','high8']:
            source=P/f'quadratic_lookup_{name}.json'
            if source.exists():quadratic_programs.append(json.loads(source.read_text()))
    def anf(target,table):
        if quadratic_lookups:
            program=next((p for p in quadratic_programs if p['width']==len(target) and p['table']==list(table)),None)
            if program is not None:
                from quadratic_lookup import load
                b.free(target)
                return load(b,list(addr),program)
        if lookup_helpers is None:
            old._anf_lookup(b,addr,target,table)
        else:
            from capped_lookup import lookup
            lookup(b,addr,target,table,lookup_helpers,borrowed=list(x[:14])+list(flags))
        return target
    measurements=[];repair=[0]*256;stages=[]
    def stage(name):
        c=b.finish_circuit()
        stages.append(dict(name=name,qubits=c.num_qubits,live_qubits=len(b.live),instructions=len(c),static_toffoli=int(c.operation_statistics().num_toffoli_like)))
    def erase(register,table):
        offset=len(measurements);measurements.extend(old._demolish(b,register));b.free(register)
        for a,v in enumerate(table):repair[a]|=int(v)<<offset
    curvature_drop=0
    while curvature_drop<7 and all(k% (1<<(curvature_drop+1))==0 for k in curvature):curvature_drop+=1
    curve_words=[k>>curvature_drop for k in curvature]
    def logical_curve(register):return [False]*curvature_drop+list(register)
    def load_curve(direct=False):
        k=b.alloc_qubits(8-curvature_drop)
        if direct or (transpose_prefix is not None and not interpolated_curve_first) or curvature != [row[0] for row in old.INVSQRT_R3_DATA['rows']]:
            k=anf(k,curve_words)
            return k
        step=b.alloc_qubits(4)
        interp=old.INVSQRT_R3_DATA['interpolation']
        packed=[base|(s<<8) for base,s in interp['rows']]
        old._adaptive_lookup(b,addr,km.array(list(k)+list(step)),packed)
        for i in range(3):
            sh=3-i;b.cx(x[14+i],k)
            add(b,step[sh:],k,step[sh-1]);b.cx(x[14+i],k)
        erase(step,[s for base,s in interp['rows']])
        return k
    # Intercept chunks avoid a full coefficient word at the lookup peak.
    assert min(intercept)>=0
    total_width=max(intercept).bit_length()
    if accumulated_fit is None:
        for offset in range(0,total_width,14):
            width=max(10,min(14,total_width-offset))
            chunk=b.alloc_qubits(width);table=[(v>>offset)&((1<<width)-1) for v in intercept]
            chunk=anf(chunk,table)
            scaled_phase(b,chunk,f[1:],Fraction(1,1<<37)*(1<<offset),
                         max_flag_value=10 if packed_exponent else None)
            erase(chunk,table)
    else:
        table=[row['intercept_high'] for row in data['rows']]
        high=anf(b.alloc_qubits(8),table);padding=b.alloc_qubits(10)
        shifted=list(high)+list(padding);b.left_rotate(shifted,flags)
        for j,q in enumerate(shifted):
            angle=Fraction(accumulated_fit['half_turns'][j]) if j<15 else Fraction(1<<(j-15),4)
            b.z_pow(q,angle)
        b.right_rotate(shifted,flags);b.free(padding);erase(high,table)
    stage('intercept_phased_and_measured')
    exponent_g=None;exponent_outcomes=None
    if packed_exponent:
        from packed_exponent import create_nonzero_flag,pack,unpack,erase_nonzero_flag
        exponent_g=create_nonzero_flag(b,flags)
        exponent_outcomes=pack(b,flags,x[:4]);flags=[];f=[x[21]]
    if transpose_prefix is None:
        k=load_curve();res=b.alloc_qubits(residual_width)
        res=anf(res,initial);inner(b,logical_curve(k),x[6:14],res)
        erase(k,curve_words)
    else:
        from transposed_inner import prebias,signed_rows
        if interpolated_curve_first:
            from mixed_arithmetic import mixed_add
            k=load_curve()
            res=b.alloc_qubits(residual_width);res=anf(res,initial)
            mixed_add(b,x[6:14],res[2:],subtract=True,
                      gidney_prefix=transpose_prefix,tail_scratch=prebias_tail,
                      borrowed=list(x)+list(flags)+list(k))
            mixed_add(b,x[12:14],res,gidney_prefix=transpose_prefix,
                      tail_scratch=prebias_tail,
                      borrowed=list(x)+list(flags)+list(k))
        else:
            res=b.alloc_qubits(residual_width);res=anf(res,initial)
            prebias(b,x[6:14],res)
            k=load_curve()
        def consume(j,q):erase([q],[(v>>j)&1 for v in curvature])
        signed_rows(b,logical_curve(k),x[6:14],res,
                    gidney_prefix=transpose_prefix,consume=consume)
    stage('inner_forward_curvature_measured')
    c=b.alloc_qubits(coarse_width);c=anf(c,coarse)
    add(b,res[coarse_bits+1:],c)
    derivative=list(res[1:coarse_bits+1])+list(c)
    accumulated_handle=None
    if accumulated_fit is not None:
        from derivative_lookup import load as load_outer,release as release_outer
        from outer_arithmetic import signed_rows_packed
        program=json.loads((P/'derivative_aided_intercept_b37504_program.json').read_text())
        accumulated_handle=load_outer(b,list(addr),list(res),list(c),program)
        outer_word=accumulated_handle['word'];zero=b.alloc_qubits(1)[0]
        signed_rows_packed(b,derivative,x[:14],exponent_g,[zero]+list(outer_word),max_qubits=outer_max_qubits,row_plan=outer_row_plan,adder_family=outer_adder_family)
        b.cx(derivative[12],zero);b.free(zero)
        stage('rounded_outer_accumulated')
    if consuming_intercept_control:
        assert not staged_intercept_control and packed_exponent and coarse_bits==10 and residual_width==12 and coarse_width==7
        from quadratic_lookup import load_consuming_intercept,release_consuming_intercept
        handle=load_consuming_intercept(b,list(addr),list(res),list(c))
        stage('consuming_intercept_live_with_derivative')
        loaded,new_residual=release_consuming_intercept(b,handle);res=km.array(new_residual)
        derivative=list(res[1:coarse_bits+1])+list(c)
        erase(loaded,[row['intercept_low']&131071 for row in data['rows']])
        stage('consuming_intercept_control_cleaned')
    if staged_intercept_control:
        assert packed_exponent and coarse_bits==10 and residual_width==12 and coarse_width==7
        from staged_intercept import load_from_residual,release,recover_residual
        low_table=[row['intercept_low'] for row in data['rows']]
        handle=load_from_residual(b,list(addr),low_table,list(res),list(c),borrowed=list(x[:14]))
        stage('staged_intercept_loaded_with_derivative')
        loaded=release(b,handle);res=km.array(recover_residual(b,handle))
        derivative=list(res[1:coarse_bits+1])+list(c)
        erase(loaded,[v&131071 for v in low_table])
        stage('staged_intercept_control_cleaned')
    if packed_exponent:
        flags=unpack(b,x[:4],exponent_g,exponent_outcomes)
        f=[x[21]]+list(flags)
    suspended=None
    if suspended_address_bits:
        from address_suspension import suspend,restore
        suspended=suspend(b,addr,suspended_address_bits)
    if accumulated_fit is None:
        scaled_phase(b,derivative,f[1:],Fraction(16383,1<<50),
                     [(x[i],-Fraction(1<<(i+1),1<<50)) for i in range(14)],
                     normalized_coordinate_controls=True,
                     predicate_scratch=res[0] if packed_exponent else None,
                     max_flag_value=10 if packed_exponent else None)
    else:
        from cyclic_phase import phase_low
        phase_low(b,outer_word,flags,exponent_g,accumulated_fit['half_turns'][15:])
    stage('outer_product_phased')
    if suspended is not None:
        restore(b,addr,derivative,suspended,method=suspension_method)
        stage('address_restored_from_derivative')
    if packed_exponent:
        exponent_outcomes=pack(b,flags,x[:4]);flags=[];f=[x[21]]
    if accumulated_handle is not None:
        zero=b.alloc_qubits(1)[0];b.cx(derivative[12],zero)
        signed_rows_packed(b,derivative,x[:14],exponent_g,[zero]+list(outer_word),inverse=True,max_qubits=outer_max_qubits,row_plan=outer_row_plan,adder_family=outer_adder_family)
        b.free(zero)
        loaded,res=release_outer(b,accumulated_handle)
        bits=program['retained_output_bits']
        erase(loaded,[sum(((v>>bit)&1)<<j for j,bit in enumerate(bits)) for v in program['table']])
        derivative=list(res[1:coarse_bits+1])+list(c)
        stage('rounded_outer_reversed_and_lookup_released')
    add(b,res[coarse_bits+1:],c,subtract=True);erase(c,coarse)
    # The doubled derivative is exactly even. Reuse its known-zero low bit
    # during curvature reload, then supply a clean slot to the inverse.
    b.free(res[0]);remaining=list(res[1:])
    k=load_curve(direct=interpolated_curve_first);res=km.array([b.alloc_qubits(1)[0]]+remaining)
    if transpose_prefix is None:
        inner(b,logical_curve(k),x[6:14],res,inverse=True)
        erase(k,curve_words)
    else:
        signed_rows(b,logical_curve(k),x[6:14],res,inverse=True,
                    gidney_prefix=transpose_prefix,consume=consume)
        prebias(b,x[6:14],res,inverse=True)
    erase(res,initial)
    old._repair_anf(b,addr,repair,measurements)
    stage('all_coefficient_frames_repaired')
    if packed_exponent:
        flags=unpack(b,x[:4],exponent_g,exponent_outcomes)
        f=[x[21]]+list(flags)
        erase_nonzero_flag(b,exponent_g,flags)
    denormalize(b,x,flags,f)
    circuit=b.finish_circuit();stats=circuit.operation_statistics()
    nrot=int(stats.num_z_pow(min_clifford_hierarchy_level=4))
    margin=(accumulated_fit or refit)['minimum_margin_turns'];eps=math.pi*margin/nrot
    summary=dict(evidence='estimate: native generated circuit size and numerical model margin; official verification required',
                 num_qubits=circuit.num_qubits,static_toffoli=int(stats.num_toffoli_like),
                 allocation_peak=b.peak,
                 curvature_stored_bits=8-curvature_drop,
                 arithmetic_prefix=arithmetic_prefix,
                 tail_scratch=tail_scratch,
                 transpose_prefix=transpose_prefix,
                 coarse_bits=coarse_bits,residual_width=residual_width,coarse_width=coarse_width,
                 lookup_helpers=lookup_helpers,
                 interpolated_curve_first=interpolated_curve_first,
                 prebias_tail=prebias_tail,
                 suspended_address_bits=suspended_address_bits,
                 suspension_method=suspension_method,
                 packed_exponent=packed_exponent,
                 staged_intercept_control=staged_intercept_control,
                 quadratic_lookups=quadratic_lookups,
                 consuming_intercept_control=consuming_intercept_control,
                 accumulated_outer_width=accumulated_outer_width,outer_max_qubits=outer_max_qubits,
                 outer_adder_family=outer_adder_family,
                 outer_row_plan=outer_row_plan,
                 rotations=nrot,t=int(stats.num_t_like),ops=len(circuit),
                 numerical_margin_turns=margin,rotation_t_over_4=(nrot*(.56*math.log2(1/eps)+5.3)+stats.num_t_like)/4,
                 stages=stages)
    return circuit,summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--emit',action='store_true');p.add_argument('--name',default='lean_factored_q56_v2')
    p.add_argument('--table',type=Path);p.add_argument('--refit',type=Path)
    p.add_argument('--arithmetic-prefix',type=int);p.add_argument('--tail-scratch',type=int)
    p.add_argument('--transpose-prefix',type=int);p.add_argument('--coarse-bits',type=int,default=10)
    p.add_argument('--lookup-helpers',type=int)
    p.add_argument('--interpolated-curve-first',action='store_true')
    p.add_argument('--prebias-tail',type=int,default=3)
    p.add_argument('--suspended-address-bits',type=int,default=0)
    p.add_argument('--suspension-method',choices=['ripple','materialized','auto'],default='auto')
    p.add_argument('--packed-exponent',action='store_true')
    p.add_argument('--staged-intercept-control',action='store_true')
    p.add_argument('--quadratic-lookups',action='store_true')
    p.add_argument('--consuming-intercept-control',action='store_true')
    p.add_argument('--accumulated-outer-width',type=int)
    p.add_argument('--outer-max-qubits',type=int,default=57)
    p.add_argument('--outer-adder-family',choices=['borrowed','checkpoint'],default='borrowed')
    p.add_argument('--outer-row-plan',type=Path);args=p.parse_args()
    row_plan=json.loads(args.outer_row_plan.read_text())['best'] if args.outer_row_plan else None
    circuit,summary=build(args.table,args.refit,args.arithmetic_prefix,args.tail_scratch,args.transpose_prefix,args.coarse_bits,args.lookup_helpers,args.interpolated_curve_first,args.prebias_tail,args.suspended_address_bits,args.suspension_method,args.packed_exponent,args.staged_intercept_control,args.quadratic_lookups,args.consuming_intercept_control,args.accumulated_outer_width,args.outer_max_qubits,row_plan,args.outer_adder_family)
    (P/'lean_factored_price.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.emit:
        dest=W/'out/candidates'/args.name;dest.mkdir(exist_ok=False)
        circuit.to_file(str(dest/'invsqrt.kmb'),format='kmb');circuit.to_file(str(dest/'invsqrt.kmx'),format='kmx')
        sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest();summary['sha256']=sha
        (dest/'parameters.json').write_text(json.dumps(summary,indent=2)+'\n')
        (dest/'PROVENANCE.md').write_text(f'''# Accumulator-free inverse-root research control

Generated by `out/builder/lean_factored.py` using the independently recovered
public coefficient table, a per-leaf full-domain intercept refit, signed
temporary-AND arithmetic on a doubled derivative residual, and exact cyclic
phase scaling. SHA-256 `{sha}`.

This is a deliberately retained **negative-cost architecture experiment**.
It reduces storage but increases the arbitrary-rotation synthesis bill. No
improvement is claimed. Universal local adder proofs are in
`out/builder/lean_arithmetic_proof.json`; the final numerical and normalization
contracts require the accompanying official verifier JSONs.

Normalization, curvature interpolation and ANF lookup/repair helpers derive
from the staged `refs/inv-cx/tools/build_public_r3.py` research builder.
''')
    print(json.dumps(summary,indent=2))
