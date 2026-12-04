"""Stream a certified base-line product-reuse recipe to native KMB.

Atakan Aldemir's GL(2,2) reuse and MAIDANG / daifanhao's retained-chain
techniques, independently implemented here on the credited Syed V7 circuit.
"""
import argparse,collections,hashlib,json,subprocess,sys,tempfile
from pathlib import Path

BASE_SHA='7b6cbb92a7977dc7fd4917ae02496ea7ce51bd1114790e8ddadb1ccd5eda9ec3'
def correction(e,target,phase=False,bit=None):
    out=[];c=e['corr'];s=f' if b{bit}' if bit is not None else ''
    for mask,k in ((1,'a'),(2,'b')):
        if c&mask:out.append(f'Z q{e[k]}{s}\n' if phase else f'CX q{e[k]} q{target}\n')
    if c&4:out.append(f'NEG{s}\n' if phase else f'X q{target}\n')
    return out

def edits(plan,bitbase=101371):
    replace={};before=collections.defaultdict(list)
    for i,r in enumerate(plan['routes']):
        f,e,path=r['first'],r['last'],r['path'];cf,cl=path[0]['q'],path[-1]['q'];bit=bitbase+i
        assert f['line'] not in replace and e['line'] not in replace
        expect=f"{f['op']} q{f['a']} q{f['b']} q{f['t']}\n"
        lines=[f"CCX q{f['a']} q{f['b']} q{cf}\n"]+correction(f,cf)
        if f['op']=='CCX':lines+=[f'CX q{cf} q{f["t"]}\n']+correction(f,f['t'])
        else:
            assert f['corr']==0,'phase first-use corrections need explicit support'
            lines+=[f'CZ q{cf} q{f["t"]}\n']
        replace[f['line']]=(expect,lines)
        for left,right in zip(path,path[1:]):
            assert left['hi']==right['lo']
            before[right['lo']].append(f'SWAP q{left["q"]} q{right["q"]}\n')
        expect=f"{e['op']} q{e['a']} q{e['b']} q{e['t']}\n"
        if e['op']=='CCX':lines=[f'CX q{cl} q{e["t"]}\n']+correction(e,e['t'])
        else:
            lines=[f'CZ q{cl} q{e["t"]}\n']
            for mask,k in ((1,'a'),(2,'b')):
                if e['corr']&mask:lines.append(f'CZ q{e[k]} q{e["t"]}\n')
            if e['corr']&4:lines.append(f'Z q{e["t"]}\n')
        lines+=[f'HMR q{cl} b{bit}\n',f'CZ q{e["a"]} q{e["b"]} if b{bit}\n']+correction(e,cl,phase=True,bit=bit)
        replace[e['line']]=(expect,lines)
    return replace,before

def emit_text(base,plan,out,bitbase=101371):
    replace,before=edits(plan,bitbase);count=0;removed=0
    deletes={e['line']:e for e in plan.get('delete_gates',[])}
    assert not set(deletes)&set(replace)
    with open(base) as f,open(out,'w') as g:
        for n,line in enumerate(f,1):
            g.writelines(before.get(n,()))
            if n in deletes:
                assert line.strip()==deletes[n]['gate'],(n,line,deletes[n]);removed+=1;continue
            if n in replace:
                expected,new=replace[n];assert line==expected,(n,line,expected);g.writelines(new);count+=1
            else:g.write(line)
    assert count==2*len(plan['routes'])
    assert removed==len(deletes)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',default='/home/omen/vqcwork/fleet/base/dqi.kmx');ap.add_argument('--plan',required=True);ap.add_argument('--output',required=True)
    ap.add_argument('--bit-base',type=int,default=101371);a=ap.parse_args();plan=json.loads(Path(a.plan).read_text())
    output=Path(a.output);output.parent.mkdir(parents=True,exist_ok=True)
    if output.suffix=='.kmx':emit_text(a.base,plan,output,a.bit_base);return
    with tempfile.TemporaryDirectory(dir=output.parent,prefix='build-') as td:
        text=Path(td)/'edited.kmx';emit_text(a.base,plan,text,a.bit_base)
        sys.path.insert(0,'/home/omen/vqcwork/comp/kickmix');import kickmix as km
        c=km.Circuit.from_file(text,format='kmx');assert c.num_qubits==892
        c.to_file(output,format='kmb')
        with open(output,'rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        result={'sha256':sha,'qubits':c.num_qubits,'bits':c.num_bits,'static_toffoli':c.operation_statistics().num_toffoli_like,'routes':len(plan['routes']),'deleted_gates':len(plan.get('delete_gates',[]))}
        Path(str(output)+'.build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

if __name__=='__main__':main()
