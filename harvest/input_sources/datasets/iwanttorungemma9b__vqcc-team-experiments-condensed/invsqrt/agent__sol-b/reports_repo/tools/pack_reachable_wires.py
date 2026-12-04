"""Allocate physical wires from exact all-outcome reachable basis support.

The profile must belong to this exact source and cover the full input domain.
Zero-input HMR randomness is generated on one initial clean scratch wire and
copied at its original classical assignment. Unconditional SWAP is a naming
change. Other operations use actual occupied physical slots. A compact suffix
is exported only after every slot above its width is provably clean.
"""
from pathlib import Path
import argparse,json,re,hashlib
import kickmix as km
W=Path('/workspaces/dfthc_work/sol_inv2')

def compile_source(lines,profile,compact_after,limit):
    events={n:int(mask,16) for n,mask,count in profile}
    masks=[];mask=(1<<22)-1
    for n,line in enumerate(lines,1):
        before=mask;mask=events.get(n,mask);masks.append((before,mask))
    qpattern=re.compile(r'^q(\d+)$')
    fresh=max(int(x) for l in lines for x in re.findall(r'\bb(\d+)\b',l))+1
    blank={}
    for n,line in enumerate(lines,1):
        p=line.split()
        if p[0]=='HMR' and not(masks[n-1][0]>>int(p[1][1:])&1):blank[n]=fresh;fresh+=1
    out=lines[:23]+[f'HMR q22 b{b}' for b in blank.values()]
    allocation={j:j for j in range(22)};peak=22;after_line_map={};skipped=[];suffix_start=None
    def allocate(j,cap):
        if j in allocation:return
        free=[p for p in range(cap) if p not in allocation.values()]
        if not free:raise RuntimeError(('No physical slot',n,j,allocation))
        allocation[j]=free[0]
    for n,line in enumerate(lines[23:],24):
        p=line.split();op=p[0];ids=[int(t[1:]) for t in p if qpattern.fullmatch(t)]
        before,after=masks[n-1];cap=limit if suffix_start is not None else 62
        assert set(allocation)=={j for j in range(62) if before>>j&1},(n,op,'pre-map')
        local=[]
        if op=='R':
            # The separate exact certificate proves every conditional R clean.
            assert before==after,(n,line,'dirty reset')
            skipped.append([n,'certified clean reset'])
        elif op=='HMR' and n in blank:
            bit=p[2];body=[f'BIT_STORE0 {bit}',f'BIT_INVERT {bit} if b{blank[n]}']
            local=([f'PUSH_CONDITION if {p[-1]}']+body+['POP_CONDITION']) if 'if' in p else body
        elif op=='SWAP' and len(p)==3:
            a,b=ids;va=allocation.pop(a,None);vb=allocation.pop(b,None)
            if va is not None:allocation[b]=va
            if vb is not None:allocation[a]=vb
        elif op in ('Z','CZ','CCZ','Z_POW') and any(not(before>>j&1) for j in ids):
            skipped.append([n,'diagonal on exact zero'])
        elif op in ('CX','CCX','CSWAP') and any(not(before>>j&1) for j in (ids[:-1] if op!='CSWAP' else ids[:1])):
            skipped.append([n,'exact zero control'])
        elif op in ('X','CX','CCX') and not((before|after)>>ids[-1]&1):
            skipped.append([n,'write remains exactly zero'])
        elif op in ('SWAP','CSWAP') and not any((before|after)>>j&1 for j in ids[-2:]):
            skipped.append([n,'swap of exact zeros'])
        else:
            for j in ids:allocate(j,cap)
            local=[' '.join(f'q{allocation[int(t[1:])]}' if qpattern.fullmatch(t) else t for t in p)]
        peak=max(peak,len(allocation))
        out+=local
        for j in list(allocation):
            if not(after>>j&1):del allocation[j]
        if n==compact_after:
            assert after.bit_count()<=limit
            for j,slot in list(allocation.items()):
                if slot>=limit:
                    free=next(p for p in range(limit) if p not in allocation.values())
                    out.append(f'SWAP q{slot} q{free}');allocation[j]=free
            suffix_start=len(out)
            suffix_entry=allocation.copy()
        after_line_map[n]=len(out)
    assert set(allocation)==set(range(22))
    for j in range(22):
        slot=allocation[j]
        if slot==j:continue
        other=next((k for k,v in allocation.items() if v==j),None)
        out.append(f'SWAP q{slot} q{j}');allocation[j]=j
        if other is not None:allocation[other]=slot
    return out,dict(peak_allocated=peak,blank_measurements=len(blank),skipped=skipped,
                    suffix_start=suffix_start,suffix_entry_map=suffix_entry,
                    suffix_limit=limit,source_boundary=compact_after,source_to_output=after_line_map)

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',default='out/candidates/syed_outer61_bridge_v1/invsqrt.kmx');p.add_argument('--profile',default='out/analysis/syed_outer_width_stage3_liveness_full.json');p.add_argument('--basis',default='out/analysis/syed_outer_width_stage3_basis_full.json');p.add_argument('--name',default='syed_outer61_packed_v1');p.add_argument('--compact-after',type=int,default=19000);p.add_argument('--limit',type=int,default=61);a=p.parse_args()
    data=json.loads((W/a.profile).read_text());cert=json.loads((W/a.basis).read_text())
    assert data['full_domain'] and cert['full_domain'] and not cert['dirty_resets'] and not cert['checks']['final_errors']
    ls=(W/a.source).read_text().splitlines()
    out,meta=compile_source(ls,data['profile'],a.compact_after,a.limit)
    dest=W/'out/candidates'/a.name;dest.mkdir(exist_ok=False)
    c=km.Circuit('\n'.join(out));c.to_file(str(dest/'invsqrt.kmb'),format='kmb');c.to_file(str(dest/'invsqrt.kmx'),format='kmx')
    suffix=out[meta['suffix_start']:]
    assert max(int(v) for l in suffix for v in re.findall(r'\bq(\d+)\b',l))<a.limit
    (dest/'outer61_suffix.kmx').write_text('\n'.join(suffix)+'\n')
    meta.update(source=a.source,profile=a.profile,basis=a.basis,sha256=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest())
    (dest/'parameters.json').write_text(json.dumps(meta,indent=2))
    (dest/'PROVENANCE.md').write_text(f'''# Physical allocation of the Syed 61-wire suffix

SHA-256 `{meta['sha256']}`. Built by `out/tools/pack_reachable_wires.py` from `{a.source}` and its exact all-input/all-outcome basis-support certificate. Syed Asad Ali Apache-2.0 public circuit lineage, with Sol-B rewrites.

After source boundary {a.compact_after}, all physical instructions use only q0..q{a.limit-1}. `outer61_suffix.kmx` and the entry register map in parameters.json are integration artifacts, not stand-alone submissions. The complete circuit still has a Q62 prefix. Zero-input measurements are presampled on a clean initial scratch wire and copied at their original sites. Every original conditional guard is preserved. A native independent all-outcome feature/basis audit and two official salts are still required for this physical packing.
''')
    print('PACKED',c.num_qubits,len(c),'blank',meta['blank_measurements'],'skips',len(meta['skipped']),'suffix',meta['suffix_start'])

if __name__=='__main__':main()
