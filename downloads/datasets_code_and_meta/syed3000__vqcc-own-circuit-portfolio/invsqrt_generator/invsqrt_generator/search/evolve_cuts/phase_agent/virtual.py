"""Search synthetic cubics on removed CCX cones for a second absorption at another native nonlinear gate."""
from general import *
def find_cuts(records,N=32768):
    s,_=trace(N,302)
    for rec in records:
        i=rec['line']; q,mask,_,guard=s[i]
        lo,hi=rec['interval']; a,b=rec['controls'];third=mask if rec.get('constant') else 0
        for k in rec['parity']:third^=q[k]
        v=[q[a]&mask,q[b]&mask,third&mask]; sub=span(v+[mask]); first=max((t for _,t in guard),default=0)
        if rec.get('extra_guard'):continue
        for j,(p,act,scope,g) in s.items():
            if lo<=j<=hi or 8400<=j<=9500 or ops[j].name=='CCZ' or j<=first or mask&~act:continue
            u,w,t=ops[j].qs
            pp=p.copy()
            if ops[j].name=='CSWAP':pp[w]^=pp[t]
            x=pp[u]&mask;y=pp[w]&mask
            if x not in sub or y not in sub:continue
            basis=span([mask,x,y])
            if len(set(basis))<8:continue
            for k,l in enumerate(v):
                if l in basis:continue
                ss=solve([mask]+[pv&mask if wi!=t else 0 for wi,pv in enumerate(pp)],l)
                price=0
                if ss is None:ss=solve([mask]+[pv&mask for pv in pp],l);price=3
                if ss is not None:
                    print('VIRTUAL_HIT',i,j,'price',price,'coeff',hex(ss),'forms',sub.index(x),sub.index(y),k,'guard',guard,'rec',rec,flush=True);break
if __name__=='__main__':find_cuts(json.loads(Path(sys.argv[1]).read_text()))
