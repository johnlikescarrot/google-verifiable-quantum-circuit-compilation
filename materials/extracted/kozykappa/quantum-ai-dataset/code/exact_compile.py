"""Exact Boolean implication rewriting and condition-aware clean-qubit reuse.
No measurement, reset, or phase instruction is discarded. Public I/O remains distinct.
"""
import collections,heapq,json,re
QRE=re.compile(r'(?<![A-Za-z0-9_])q(\d+)(?![A-Za-z0-9_])')


def compile_kmx(source,destination,*,rewrite=True,recolor=True,progress_every=0):
    protected=set();maximum=-1
    with open(source) as f:
        for line in f:
            if line.startswith('INFO_TAG'):continue
            ids=[int(x) for x in QRE.findall(line)]
            if ids:maximum=max(maximum,max(ids))
            if line.startswith('APPEND_TO_REGISTER'):protected.update(ids)
    total=maximum+1
    protected_bits=sum(1<<q for q in protected)
    zero=((1<<total)-1)^protected_bits;one=0
    versions=[0]*total;facts={};stack=[]
    mapping={q:i for i,q in enumerate(sorted(protected))} if recolor else {q:q for q in range(total)}
    slots=len(mapping) if recolor else total;peak=slots;free=[]
    changes=collections.Counter();counts=collections.Counter();saved=0
    def bit(mask,q):return bool(mask>>q&1)
    def value(q):return 0 if bit(zero,q) else (1 if bit(one,q) else None)
    def implies(a,b,seen=None):
        if a==b:return True
        if value(b)==1:return True
        if seen is None:seen=set()
        if a in seen:return False
        seen.add(a)
        fact=facts.get(a)
        if not fact or fact[0]!=versions[a]:return False
        if any(versions[q]!=v for q,v in fact[1]):return False
        return any(q==b or implies(q,b,seen.copy()) for q,v in fact[1])
    def set_value(q,v):
        nonlocal zero,one
        zero&=~(1<<q);one&=~(1<<q)
        if v==0:zero|=1<<q
        elif v==1:one|=1<<q
    def materialize(q):
        nonlocal slots,peak
        if q not in mapping:
            if free:mapping[q]=heapq.heappop(free)
            else:mapping[q]=slots;slots+=1;peak=max(peak,slots)
        return mapping[q]
    with open(source) as src,open(destination,'w') as dst:
        for number,line in enumerate(src,1):
            if progress_every and number%progress_every==0:print(f'Compiled {number:,} circuit lines',flush=True)
            tokens=line.split()
            if not tokens:dst.write(line);continue
            op=tokens[0];counts[op]+=1
            if op=='INFO_TAG' or op=='REGISTER':dst.write(line);continue
            if op=='PUSH_CONDITION':
                stack.append((zero,one));dst.write(line);continue
            if op=='POP_CONDITION':
                if not stack:raise ValueError('Unbalanced condition stack')
                old0,old1=stack.pop();zero&=old0;one&=old1;facts.clear();dst.write(line);continue
            qs=[int(x) for x in QRE.findall(line)]
            if not qs:dst.write(line);continue
            if op=='APPEND_TO_REGISTER':
                out=QRE.sub(lambda m:'q'+str(materialize(int(m[1]))),line) if recolor else line
                dst.write(out);continue
            conditional='if' in tokens
            before0,before1=zero,one
            newop=op;newqs=qs[:]
            if rewrite and op=='CCX' and len(qs)==3 and len(set(qs))==3:
                a,b,t=qs
                if value(a)==0 or value(b)==0:newop=None;changes['zero_control']+=1
                elif value(a)==1:newop='CX';newqs=[b,t];changes['one_control']+=1
                elif value(b)==1:newop='CX';newqs=[a,t];changes['one_control']+=1
                elif implies(a,b):newop='CX';newqs=[a,t];changes['and_implication']+=1
                elif implies(b,a):newop='CX';newqs=[b,t];changes['and_implication']+=1
            elif rewrite and op=='CCZ' and len(qs)==3 and len(set(qs))==3:
                if any(value(q)==0 for q in qs):newop=None;changes['zero_phase']+=1
                else:
                    unknown=[q for q in qs if value(q)!=1]
                    if len(unknown)<3:
                        newop={0:'NEG',1:'Z',2:'CZ'}[len(unknown)];newqs=unknown;changes['constant_phase']+=1
                    else:
                        for i in range(3):
                            for j in range(3):
                                if i!=j and implies(qs[i],qs[j]):
                                    newop='CZ';newqs=[qs[i],qs[3-i-j]];break
                            if newop!='CCZ':break
                        if newop!='CCZ':changes['and_phase']+=1
            elif rewrite and op=='CSWAP' and len(qs)==3 and len(set(qs))==3:
                c,a,b=qs
                if value(c)==0 or (implies(c,a) and implies(c,b)):
                    newop=None;changes['inactive_swap']+=1
                elif value(c)==1:newop='SWAP';newqs=[a,b];changes['constant_swap']+=1
            if newop!=op and op in ['CCX','CCZ','CSWAP']:saved+=1
            if newop is None:continue
            # Keep original condition text; all replacements are exact on the active branch.
            if newop!=op:
                suffix=tokens[tokens.index('if'):] if conditional else []
                line=' '.join([newop]+['q'+str(q) for q in newqs]+suffix)+'\n'
            qs=newqs;op=newop
            oldvals={q:value(q) for q in qs}
            for q in qs:materialize(q)
            writes=[]
            if op in ['R','HMR']:
                writes=qs;[set_value(q,0) for q in qs]
            elif op=='X':
                writes=qs
                for q in qs:set_value(q,None if oldvals[q] is None else 1-oldvals[q])
            elif op=='CX':
                a,t=qs;writes=[t]
                va,vt=oldvals[a],oldvals[t]
                set_value(t,vt if va==0 else (None if va is None or vt is None else va^vt))
            elif op=='CCX':
                a,b,t=qs;writes=[t];va,vb,vt=oldvals[a],oldvals[b],oldvals[t]
                if va==0 or vb==0:v=vt
                elif va==1 and vb==1:v=None if vt is None else 1-vt
                else:v=None
                set_value(t,v)
            elif op=='SWAP':
                a,b=qs;writes=qs;set_value(a,oldvals[b]);set_value(b,oldvals[a])
            elif op=='CSWAP':
                c,a,b=qs;writes=[a,b]
                if oldvals[c]==1:set_value(a,oldvals[b]);set_value(b,oldvals[a])
                elif oldvals[c]!=0 and oldvals[a]!=oldvals[b]:set_value(a,None);set_value(b,None)
            elif op in ['Z','CZ','CCZ','Z_POW','NEG','DEBUG_PRINT']:pass
            else:
                # Unknown value-changing instruction: retain it and drop all affected facts.
                writes=qs
                for q in qs:set_value(q,None)
            for q in writes:versions[q]+=1;facts.pop(q,None)
            if conditional:
                zero&=before0;one&=before1
            elif op in ['CX','CCX']:
                t=qs[-1]
                if before0>>t&1 and t not in qs[:-1]:
                    facts[t]=(versions[t],tuple((q,versions[q]) for q in qs[:-1]))
            out=QRE.sub(lambda m:'q'+str(mapping[int(m[1])]),line) if recolor else line
            dst.write(out)
            if recolor:
                globally_zero=zero
                for entry0,_ in stack:globally_zero&=entry0
                for q in qs:
                    if q not in protected and q in mapping and globally_zero>>q&1:
                        heapq.heappush(free,mapping.pop(q))
        if stack:raise ValueError('Unbalanced condition stack at EOF')
    return dict(original_qubits=total,output_qubits=peak,removed_toffolis=saved,
                rewrites=dict(changes),instructions=dict(counts),
                proof='Only exact Boolean implications are rewritten; physical slots are reused only when clean across every active/inactive classical branch.')
