"""Run the public source constructor with an experimental lower scratch ceiling.

Only changes the selector's permitted parameter range in memory. Never edits bundle.
All public notices remain in bundle/public_decoder/NOTICE.md and its credited source.
"""
import argparse, importlib.util, json, sys, collections
from pathlib import Path

W=Path(__file__).resolve().parents[2]
SOURCE=W/'bundle/public_decoder/public_source/lean_v3_source'

def main():
    p=argparse.ArgumentParser();p.add_argument('--ceiling',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--emit',action='store_true');a=p.parse_args()
    base=SOURCE/'parent/parent/parent/parent'
    paths=[SOURCE/'tools',base/'tools',SOURCE/'parent/parent/parent/tools',SOURCE/'parent/parent/tools',SOURCE/'parent/tools']
    sys.path[:0]=list(map(str,paths))
    for name in ['carry_width_select','carry_flag_mbu']:
        file=SOURCE/'tools'/f'{name}.py'
        spec=importlib.util.spec_from_file_location(name,file)
        m=importlib.util.module_from_spec(spec);sys.modules[name]=m
        txt=file.read_text().replace('assert 889<=ceiling<=900','assert 840<=ceiling<=900').replace('assert 889 <= ceiling <= 900','assert 840 <= ceiling <= 900')
        exec(compile(txt,str(file),'exec'),m.__dict__)
    spec=importlib.util.spec_from_file_location('source_constructor',SOURCE/'tools/q26_transfer_build.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=SOURCE
    args=json.loads((SOURCE/'SOURCE_ARGS.json').read_text())
    for opt in ['--ceiling','--flag-mbu-ceiling']:args[args.index(opt)+1]=str(a.ceiling)
    # The supplied packet lacks the dry_builder helper named by its optional
    # dry-profile path. Use an actual builder and observe allocations instead.
    import kickmix as km
    orig=km.CircuitBuilder
    profile={'live':{},'peaks':{},'stack':[]}
    def location():
        frames=[];f=sys._getframe(2)
        while f is not None and len(frames)<5:
            if '/source/' in f.f_code.co_filename:
                frames.append(f'{Path(f.f_code.co_filename).name}:{f.f_code.co_name}:{f.f_lineno}')
            f=f.f_back
        return ' <- '.join(frames)
    class Mark:
        def __init__(self,inner,name):self.inner,self.name=inner,name
        def __enter__(self):
            profile['stack'].append(self.name);return self.inner.__enter__()
        def __exit__(self,*args):
            result=self.inner.__exit__(*args);profile['stack'].pop();return result
    class Observed:
        def __init__(self,*args,**kwargs):self._b=orig(*args,**kwargs)
        def __getattr__(self,name):return getattr(self._b,name)
        def alloc_bits(self,n,*args,**kwargs):return self._b.alloc_bits(n,*args,**kwargs)
        def mark(self,name,*args,**kwargs):return Mark(self._b.mark(name,*args,**kwargs),name)
        def alloc_qubits(self,n,*args,**kwargs):
            qs=self._b.alloc_qubits(n,*args,**kwargs);site=location()
            for q in qs:profile['live'][str(q)]=site
            stage='/'.join(profile['stack'][:1]) or 'unmarked'
            live=self._b.num_allocated_qubits
            if live>profile['peaks'].get(stage,{}).get('Q',0):
                profile['peaks'][stage]={'Q':live,'site':site,'work_owners':dict(collections.Counter(v for k,v in profile['live'].items() if int(k[1:])>=840))}
            return qs
        def free(self,qs,*args,**kwargs):
            try:arr=list(qs)
            except TypeError:arr=[qs]
            for q in arr:profile['live'].pop(str(q),None)
            return self._b.free(qs,*args,**kwargs)
    km.CircuitBuilder=Observed
    args+=['--packet',str(base/'packet'),'--repair-bank',str(base/'repair'),'--phase3-proof',str(SOURCE/'proofs/phase3_unit.json'),'--out',str(a.out.resolve())]
    sys.argv=[str(SOURCE/'tools/q26_transfer_build.py'),*args]
    m.main()
    (a.out.resolve()/'allocation_profile.json').write_text(json.dumps(profile['peaks'],indent=2)+'\n')

if __name__=='__main__':main()
