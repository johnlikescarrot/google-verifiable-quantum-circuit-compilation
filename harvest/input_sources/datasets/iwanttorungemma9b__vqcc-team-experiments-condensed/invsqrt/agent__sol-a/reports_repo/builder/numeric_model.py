"""Recovered public inverse-root phase function, independently of gate replay.

The unchanged parameters reproduce all 41 native phase features and rounded
64-bit phases on the complete official domain. Coefficient changes are numeric
models until a matching circuit is compiled and officially verified. The low
stream router is a decompiled basis-only MUX network; it ignores measurements'
diagonal phases, whose correctness is a separate uncompute obligation.
"""
from pathlib import Path
from fractions import Fraction
import json,math
import numpy as np
from numba import njit
from low_stream_model import low_stream
HERE=Path(__file__).resolve().parent

def load_data(path=HERE/'model_data.json'):
 d=json.loads(Path(path).read_text());K2=np.array([r['curvature'] for r in d['rows']],dtype=np.int64);R0=np.array([r['derivative_base'] for r in d['rows']],dtype=np.int64);Y0=np.array([r['intercept_low'] for r in d['rows']],dtype=np.int64);H=np.array([r['intercept_high'] for r in d['rows']],dtype=np.int64);sign=np.array(d['low_sign_table'],dtype=np.int64);flags=np.array(d['phase_flag_table'],dtype=np.int64)
 return d,K2,R0,Y0,H,sign,flags

@njit
def feature_code(x,K2,R0,Y0,H,sign,flags):
 e=0
 while 1<<(e+1)<=x:e+=1
 s=(21-e)//2;norm=x<<(21-e);a=((norm>>14)&127)|((1-(e&1))<<7);delta=norm&16383;R=R0[a]
 for i in range(6,14):
  sh=13-i
  inc=(2*K2[a]+(1<<(sh-1) if sh else 0))>>sh
  R-=((delta>>i)&1)*inc
 V=Y0[a]+37504;gdiff=0
 for i in range(14):
  sh=13-i;base=R>>sh
  if sh>=2:base+=(R>>(sh-2))&1;inc=(R+(1<<(sh-2)))>>(sh-1)
  elif sh==1:inc=R
  else:inc=2*R
  b=(delta>>i)&1;V+=base-b*inc
  if i<4:gdiff+=(b-((sign[e,delta&15]>>i)&1))*inc
 physical=(V&~1)|((V+gdiff)&1)
 low=low_stream(physical,flags[e,delta&15]);high=(H[a]<<s)+(((V<<s)>>27)<<8);code=np.uint64(0)
 for j in range(15):code|=np.uint64((high>>j)&1)<<np.uint64(40-j)
 for j in range(26):code|=np.uint64((low>>j)&1)<<np.uint64(25-j)
 return code,(high>>15)&7

@njit
def features(xs,K2,R0,Y0,H,sign,flags):
 codes=np.empty(len(xs),dtype=np.uint64);fixed=np.empty(len(xs),dtype=np.uint8)
 for i in range(len(xs)):codes[i],fixed[i]=feature_code(int(xs[i]),K2,R0,Y0,H,sign,flags)
 return codes,fixed

def angle_units(angles):
 hi=[];lo=[]
 for angle in angles:
  f=Fraction(angle)*(1<<127)
  if f.denominator!=1: # native canonicalization rounds half-turns at bit 127
   n,d=f.as_integer_ratio();v=(2*n+d)//(2*d)
  else:v=int(f.numerator)
  v%=1<<128;hi.append(v>>64);lo.append(v&((1<<64)-1))
 return np.array(hi,dtype=np.uint64),np.array(lo,dtype=np.uint64)

@njit
def phases_from_features(codes,fixed,hiangle,loangle):
 phase=np.empty(len(codes),dtype=np.uint64)
 for i in range(len(codes)):
  hi=np.uint64(fixed[i])<<np.uint64(61);lo=np.uint64(0)
  for j in range(41):
   if (codes[i]>>np.uint64(40-j))&np.uint64(1):
    old=lo;lo+=loangle[j];hi+=hiangle[j]+np.uint64(lo<old)
  phase[i]=hi+np.uint64(lo>=np.uint64(1<<63))
 return phase

def evaluate(xs,data_path=HERE/'model_data.json',angle_override=None):
 d,K2,R0,Y0,H,sign,flags=load_data(data_path);codes,fixed=features(np.asarray(xs,dtype=np.uint64),K2,R0,Y0,H,sign,flags);hi,lo=angle_units(angle_override or d['arbitrary_rotation_half_turns']);return phases_from_features(codes,fixed,hi,lo)

if __name__=='__main__':
 import argparse,time
 p=argparse.ArgumentParser();p.add_argument('--full-check',action='store_true');a=p.parse_args();start=time.time();xs=np.arange(1,3133453 if a.full_check else 1025,dtype=np.uint64);phase=evaluate(xs)
 if a.full_check:
  old=np.load(HERE/'phases_baseline_101.npy',mmap_mode='r');assert np.array_equal(phase,old);print(json.dumps(dict(evidence='partial-check',inputs=len(xs),phase_mismatches=0,seconds=time.time()-start)))
 else:print(phase[:8].tolist())
