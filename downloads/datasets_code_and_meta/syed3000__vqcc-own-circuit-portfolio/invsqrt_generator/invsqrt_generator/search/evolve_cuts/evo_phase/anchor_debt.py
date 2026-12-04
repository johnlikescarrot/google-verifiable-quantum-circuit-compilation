"""Collect all root-dependent erasures in one dynamically masked diagonal oracle."""
import importlib.util
import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / 'anchor8_numeric' / 'monotone4'
BASE = MODEL.parent / 'monotone2'
sys.path.insert(0, str(BASE))
import build as parent

def tof(lines):
    return sum(s.startswith(('CCX ', 'CCZ ', 'CSWAP ')) for s in lines)

class RootDebt:
    def __init__(self):
        self.debts = {}
        self.flag0 = 2100

    def retire(self, values, data):
        result = []
        for j, q in enumerate(data):
            truth = tuple((int(v) >> j) & 1 for v in values)
            if any(truth):
                b = self.flag0 + len(self.debts)
                self.debts[b] = truth
                result.append(f'HMR q{q} b{b}')
        return result

    def discharge(self, address, clean):
        # Split 3+5. The left caches four nontrivial monomials. Traversing the
        # right subsets depth-first uses no more than four additional wires.
        all_coeff = [[] for _ in range(256)]
        for b, truth in self.debts.items():
            coef = list(truth)
            for j in range(8):
                step = 1 << j
                for mask in range(256):
                    if mask & step:
                        coef[mask] ^= coef[mask ^ step]
            for mask, bit in enumerate(coef):
                if bit:
                    all_coeff[mask].append(b)
        maskbit, tmpbit = 2050, 2051
        out = []
        inputs = list(address)
        def un(a,b,c):
            return [f'HMR q{c} b{tmpbit}', f'CZ q{a} q{b} if b{tmpbit}']
        left = {1<<i:inputs[i] for i in range(3)}
        leftops = []
        free = list(clean)
        for tag in range(1,8):
            if tag & (tag-1):
                lo=tag & -tag
                a,b=left[lo],left[tag^lo]; q=free.pop(0)
                left[tag]=q;out.append(f'CCX q{a} q{b} q{q}');leftops.append((a,b,q))
        def phase(righttag, rightq):
            for lm in range(8):
                coeff=all_coeff[(righttag<<3) | lm]
                if not coeff:
                    continue
                if len(coeff)==1:
                    b=coeff[0]
                else:
                    b=maskbit
                    out.append(f'BIT_STORE0 b{b}')
                    out.extend(f'BIT_INVERT b{b} if b{j}' for j in coeff)
                parts=([left[lm]] if lm else [])+([rightq] if rightq is not None else [])
                tag=('NEG','Z','CZ')[len(parts)]
                out.append(tag+''.join(f' q{q}' for q in parts)+f' if b{b}')
        def dfs(tag,last,q,sp):
            phase(tag,q)
            for i in range(last,5):
                root=inputs[i+3]
                if q is None:
                    dfs(1<<i,i+1,root,sp)
                else:
                    new=sp[0];out.append(f'CCX q{q} q{root} q{new}')
                    dfs(tag | (1<<i),i+1,new,sp[1:]);out.extend(un(q,root,new))
        dfs(0,0,None,free)
        for a,b,q in reversed(leftops):
            out.extend(un(a,b,q))
        assert tof(out)==30
        return out

def run():
    output = HERE / 'anchor_mix'
    output.mkdir(exist_ok=True)
    J=json.loads((MODEL/'complete.json').read_text())
    old_load=parent.slope_stage.load
    accountant=RootDebt()
    def collect(values,address,data,free,measured=False,decoder='tensor'):
        if measured and address==list(range(14,22)):
            return accountant.retire(values,data)
        return old_load(values,address,data,free,measured,decoder)
    # Replace the reset that XORs out a retained root-dependent truncation bit
    # with a deferred erasure. The inverse still prepares it from the root.
    src=inspect.getsource(parent.build)
    assert src.count('sf+reset+sh')==1
    src=src.replace('sf+reset+sh','sf+accountant.retire(r,[low])+sh')
    ctx=dict(vars(parent),accountant=accountant)
    exec(src,ctx)
    parent.slope_stage.load=collect
    try:
        f,u,l=ctx['build'](J,slope_dir=MODEL.parent/'monotone3',debt_bit=1800)
    finally:
        parent.slope_stage.load=old_load
    assert len(accountant.debts)>12
    rep=accountant.discharge(list(range(14,22)),list(range(26,39)))
    u+=rep
    l['debts']=len(accountant.debts);l['repayment_toffolis']=tof(rep)
    for name,ls in [('forward',f),('inverse',u)]:
        (output/(name+'.kmx')).write_text('\n'.join(ls)+'\n')
        c=parent.section(ls);l[name]=dict(ops=len(c),toffoli_like=tof(ls))
    (output/'complete.json').write_bytes((MODEL/'complete.json').read_bytes())
    (output/'loader_layout.json').write_text(json.dumps(l,indent=2))
    print({k:l[k] for k in ('debts','repayment_toffolis','forward','inverse')},flush=True)
    spec=importlib.util.spec_from_file_location('check_arm',MODEL.parent/'monotone'/'check.py')
    ck=importlib.util.module_from_spec(spec);spec.loader.exec_module(ck);ck.HERE=output;ck.check()
    report=json.loads((output/'component_check.json').read_text())
    assert report['anchor_shift_good'] and report['restore'] and report['restore_phase']
    assert report['word_fail']==report['free_fail']==0
if __name__=='__main__':
    run()
