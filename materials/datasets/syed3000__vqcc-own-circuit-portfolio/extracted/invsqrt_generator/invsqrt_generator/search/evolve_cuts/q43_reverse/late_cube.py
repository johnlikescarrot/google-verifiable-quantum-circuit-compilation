"""Find a native-product channel for the last HMR's omitted cubic phase under its reachable guard."""
from accum import *
N=98304;branch={};tar={};goals={};first=21481

def see(i,o,q,cl,rec,m,one):
 if i in (20034,20061,20121,20171):branch[i]=m
 if i==20553:branch['needed']=(branch[20034]|branch[20061]|branch[20121]|branch[20171])&~cl[193]
 if i==first:
    g=branch['needed']&m;tar['g']=g;tar['basis']=[q[10]^q[12],q[10]^q[20],one^q[11]^q[13]]
    tar['val']=tuple(x for x in tar['basis']);tar['masks']={}
    for k in list(range(150,205))+list(range(359,375))+[8004,8005,8006,8007,985,986,13035,13040]:
       tt=cl.get(k,0);tar['masks'].setdefault(tt,k)
    print('goalmask',g.bit_count(),flush=True);return
 if i<=first or o.name not in ('CCX','CSWAP'):return
 both=tar['g']&m
 if both.bit_count()<500:return
 a,b,t=o.qs;x=q[a];y=q[b]^(q[t] if o.name=='CSWAP' else 0);V=tar['basis'];vals=[V[0],V[1],V[0]^V[1],V[2],V[0]^V[2],V[1]^V[2],V[0]^V[1]^V[2]]
 for z,cond in [(both,None)]+[(both&e,(k,1)) for e,k in tar['masks'].items()]+[(both&~e,(k,0)) for e,k in tar['masks'].items()]:
    if z.bit_count()<500:continue
    F1=[h+1 for h,v in enumerate(vals) if (x^v)&z in [0,z]];F2=[h+1 for h,v in enumerate(vals) if (y^v)&z in [0,z]]
    if F1 and F2 and F1[0]!=F2[0]:
       print('cube channel',i,round(z.bit_count()/N,4),round(z.bit_count()/tar['g'].bit_count(),3),cond,F1,F2,flush=True);break
scan.run(N,681661,see)
