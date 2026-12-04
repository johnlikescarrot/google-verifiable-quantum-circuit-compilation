#!/usr/bin/env python3
"""Emit 759T clipped inverse with MBU chain cleanup and one mixed dirty ladder."""
import sys
base='/home/user/work/bundle/pkg_g15b/public_decoder_source'
sys.path[:0]=['/home/user/work/out/research/source12_width_probe',base+'/exp/next/a13',base+'/exp/next/a04',base+'/exp/next/a19',base+'/exp/new/a07',base+'/exp/new/a10',base+'/exp/new/a16']
import no_clean_source12_frobenius as src
from no_clean_source12 import Tape

def zero_chain_mbu(lines,y,out,flag):
    lines.extend(f'X q{j}' for j in y)
    lines.append(f'CCX q{y[0]} q{y[1]} q{out[0]}')
    for i in range(1,10):lines.append(f'CCX q{out[i-1]} q{y[i+1]} q{out[i]}')
    lines.append(f'CCX q{out[9]} q{y[11]} q{out[10]}')
    lines.append(f'CX q{out[10]} q{flag}')
    # Erase in reverse topological order; each HMR phase is canceled by CZ.
    lines.append(f'HMR q{out[10]} b0');lines.append(f'CZ q{out[9]} q{y[11]} if b0')
    for i in reversed(range(1,10)):
        bi=10-i
        lines.append(f'HMR q{out[i]} b{bi}')
        lines.append(f'CZ q{out[i-1]} q{y[i+1]} if b{bi}')
    lines.append(f'HMR q{out[0]} b10');lines.append(f'CZ q{y[0]} q{y[1]} if b10')
    lines.extend(f'X q{j}' for j in y)

def mcx_dirty(lines,controls,target,borrow):
    n=len(controls);assert n>=3 and len(borrow)>=n-2;work=borrow[:n-2]
    for first in (True,False):
        if first:lines.append(f'CCX q{controls[0]} q{controls[1]} q{work[0]}')
        for j in range(1,n-2):lines.append(f'CCX q{work[j-1]} q{controls[j+1]} q{work[j]}')
        lines.append(f'CCX q{work[-1]} q{controls[-1]} q{target}')
        for j in reversed(range(1,n-2)):lines.append(f'CCX q{work[j-1]} q{controls[j+1]} q{work[j]}')
        if first:lines.append(f'CCX q{controls[0]} q{controls[1]} q{work[0]}')

def erase_flag_mbu(lines,y,flag,scratch,borrow):
    # One clean pair AND reduces a 12-control predicate to 11 controls.
    lines.extend(f'X q{j}' for j in y)
    lines.append(f'CCX q{y[0]} q{y[1]} q{scratch}')
    mcx_dirty(lines,[scratch]+y[2:],flag,borrow[:9])
    # q35 now equals complemented_y0 & complemented_y1; HMR it and repair phase.
    lines.append(f'HMR q{scratch} b11')
    lines.append(f'CZ q{y[0]} q{y[1]} if b11')
    lines.extend(f'X q{j}' for j in y)

y=list(range(12));out=list(range(12,24));flag=32;scratch=35
src_borrow=list(range(24,32));dirty=[24,25,26,27,28,29,30,31,33,34]
lines=['INFO_TAG "GF(2^12) clipped inv1 out-of-place; MBU clean-chain and mixed dirty zero-flag erase"']
zero_chain_mbu(lines,y,out,flag)
lines.append('X q12')
t=Tape()
with src.source(t,y,src_borrow,inverse=True) as apply:apply([out])
for op,args in t.ops:lines.append(op.upper()+' '+' '.join(f'q{x}' for x in args))
for j in range(12):
    if (0xF2F>>j)&1:lines.append(f'CX q{flag} q{out[j]}')
erase_flag_mbu(lines,y,flag,scratch,dirty)
p='/home/user/work/out/primitives/gf12_inv1/inv1_out_of_place_759T.kmx'
open(p,'w').write('\n'.join(lines)+'\n')
ccx=sum(x.startswith('CCX ') for x in lines)
print({'path':p,'source_T':sum(op=='ccx' for op,args in t.ops),'clean_chain_compute_T':11,'mixed_flag_erase_T':37,'total_T':ccx,'clean_outputs':12,'clean_flag':1,'clean_MBU_scratch':1,'clean_total':14,'dirty_borrow_bits':10,'HMR_outcomes':12,'conditional_CZ':12,'zero_source_extension':'0xF2E','zero_fix_mask':'0xF2F'})
