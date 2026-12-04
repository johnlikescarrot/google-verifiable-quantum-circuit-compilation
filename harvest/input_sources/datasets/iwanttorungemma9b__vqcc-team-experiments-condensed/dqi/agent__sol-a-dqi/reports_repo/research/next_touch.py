"""Backward exact quantum-touch audit at selected native instruction indices."""
from pathlib import Path
import sys,json,time
import numpy as np
from numba import njit
sys.path.insert(0,str(Path(__file__).resolve().parent))
from width_profile import sections

@njit
def scan(ops,a3,b3,t3,a2,t2,a1,cb,conds,nq,points):
    i3=len(a3);i2=len(a2);i1=len(a1);ib=len(cb);ic=len(conds)
    nt=np.full(nq,len(ops),np.int64);codeq=np.full(nq,-1,np.int64)
    result=np.zeros((len(points),nq),np.int64);codes=np.zeros((len(points),nq),np.int64)
    j=len(points)-1
    for i in range(len(ops)-1,-1,-1):
        code=int(ops[i]);cat=(code&127)>>4;a=b=t=-1
        if cat==3:i3-=1;a=int(a3[i3]);b=int(b3[i3]);t=int(t3[i3])
        elif cat==2:i2-=1;a=int(a2[i2]);t=int(t2[i2])
        elif cat==1 or cat==5:i1-=1;t=int(a1[i1])
        for q in (a,b,t):
            if q>=0:nt[q]=i;codeq[q]=code
        if j>=0 and points[j]==i:result[j]=nt;codes[j]=codeq;j-=1
    assert j==-1
    return result,codes

def main():
    p=Path('out/profiles/exact128');runs=[];names=[]
    for sec in ['extract','synthesis','convert','unconvert','unsynthesis','unextract']:
        rr=np.load(p/(sec+'_peak_runs.npy'));runs.extend(rr.tolist());names.extend([sec]*len(rr))
    runs=np.array(runs,np.int64);points=runs[:,0]
    hd,h,sec,regs,arr=sections(Path('bundle/dqi_best/dqi.kmb'));start=time.monotonic()
    nt,codes=scan(*[arr[i]for i in range(1,10)],h[1],points)
    np.save('out/profiles/peak_next_touch.npy',nt);np.save('out/profiles/peak_next_codes.npy',codes);np.save('out/profiles/all_peak_runs.npy',runs)
    np.save('out/profiles/all_peak_points.npy',points)
    ev=np.load(p/'events.npy');state=np.ones(892,np.uint8);state[:840]=0;ei=0
    report=[]
    for j,((a,b),name) in enumerate(zip(runs,names)):
        while ei<len(ev) and ev[ei,0]<=a:
            i,q,z=ev[ei];state[q]=z;ei+=1
        dormant=[q for q in range(840,892)if nt[j,q]>=b and state[q]==0]
        report.append(dict(section=name,start=int(a),end=int(b),kmx_start=int(a)+54146,live_dormant_work=dormant))
    Path('out/profiles/peak_dormant.json').write_text(json.dumps(report,indent=2)+'\n')
    for sec in sorted(set(names)):
        rows=[r for r in report if r['section']==sec];print(sec,len(rows),'no dormant work',sum(not r['live_dormant_work']for r in rows),flush=True)
    print('seconds',time.monotonic()-start,flush=True)
if __name__=='__main__':main()
