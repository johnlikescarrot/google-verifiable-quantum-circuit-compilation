"""One exact cleanup rewrite on the F16+ branch. All kmb input and output are local."""
from pathlib import Path
from itertools import product
import sys
import kickmix as km
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'fusion3_reduced_anchor/reproduced/F16plus/results/invsqrt_f16_plus_v1.kmx'
def cut(text):
    start=text.index('BIT_STORE0 b8003\nBIT_INVERT b8003 if b170\nBIT_INVERT b8003 if b360')
    end=text.index('POP_CONDITION\nBIT_STORE0 b203',start)
    s=text[start:end]
    assert s.count('CCZ q21 q30 q7\n')==1 and s.count('CCX q21 q30 q7\n')==1
    s=s.replace('CCZ q21 q30 q7\n','')
    a,b,t='q21','q30','q7'
    repay=['PUSH_CONDITION if b8003',f'Z_POW {a} 1.75',f'Z_POW {b} 1.75',f'CX {a} {b}',f'Z_POW {b} 0.25',f'CX {a} {b}',f'Z_POW {t} 1.5','POP_CONDITION',f'CCX {a} {b} {t}',f'Z_POW {t} 0.5 if b8003']
    s=s.replace('CCX q21 q30 q7\n','\n'.join(repay)+'\n')
    for a,b,t in product(range(2),repeat=3):
        assert ((7*a+7*b+(a^b)+6*t+2*(t^(a*b)))%8)==4*a*b*t
    return text[:start]+s+text[end:]
if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else BASE
    dest=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent
    text=cut(source.read_text()); (dest/'invsqrt.kmx').write_text(text)
    km.Circuit(text).to_file(str(dest/'invsqrt.kmb'),format='kmb')
