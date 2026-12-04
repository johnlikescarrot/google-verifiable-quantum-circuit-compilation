from cubic import *
def main():
 for r in [20034,20061,20121,20171,17020]:
    def got(i,op,q,cl,rec,m,one):
        if i!=r:return
        N=98304; ix=np.flatnonzero(np.unpackbits(np.frombuffer(m.to_bytes(N//8,'little'),np.uint8),bitorder='little'))[:4096]
        q=[compact(z,ix,N) for z in q];full=(1<<len(ix))-1
        results=[]
        for j in range(43):
            b=Basis();b.add(full,())
            for k in range(43):
                if k!=j:b.add(q[k],(k,))
            for v,w in itertools.combinations(range(43),2):
                if j not in (v,w):b.add(q[v]&q[w],(v,w))
            sol=b.sol(q[j])
            if sol is not None:
                p=max(k for k in ops if k<i and j in ops[k].qs);n=min((k for k in ops if k>i and j in ops[k].qs),default=0)
                results.append([j,len(sol),p,n,sol])
        (H/f'space{r}.json').write_text(json.dumps(results))
        print(r,[(j,len_,i-p,n-i) for j,len_,p,n,_ in results],flush=True)
    scan.run(98304,295811,got)
if __name__=='__main__':main()
