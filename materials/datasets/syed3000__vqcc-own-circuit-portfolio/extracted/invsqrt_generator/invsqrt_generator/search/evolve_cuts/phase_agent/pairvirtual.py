from virtual import *
def pair():
    snaps,z=trace(32768,501)
    recs=json.loads((root/'fusion43_cuts/carry_agent/virtual.json').read_text())
    for i in z:recs.append(dict(row=i,a=ops[i].qs[0],b=ops[i].qs[1],L=[ops[i].qs[2]],constant=0,stop=i))
    recs.sort(key=lambda v:v['row'])
    for idx,r in enumerate(recs):
        i=r['row'];q,m,_,c=snaps[i]
        for s in recs[idx+1:]:
            j=s['row'];p,n,_,d=snaps[j]
            if r['stop']>=j:continue
            both=m&n
            if both.bit_count()<300:continue
            def sub(q,r):
                L=both if r['constant'] else 0
                for k in r['L']:L^=q[k]&both
                return span([q[r['a']]&both,q[r['b']]&both,L,both])
            A=sub(q,r);B=sub(p,s)
            ss=set(A)&set(B)
            if len(set(A))<16 or len(set(B))<16 or len(ss)<8:continue
            print('PAIR',i,j,'dim',len(ss),'active',round(both.bit_count()/32768,2),'intersect',[(A.index(x),B.index(x)) for x in ss],flush=True)
if __name__=='__main__':pair()
