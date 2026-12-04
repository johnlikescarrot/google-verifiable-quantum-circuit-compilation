from harvest import *
def main():
 N=32768;st={};ds=[]
 def visit(i,o,q,b,rec,act,full):
    if 29500<=i<=34538 and o.name in ('CCX','CSWAP','HMR','CCZ'):
        st[i]=(act,tuple(q),o,dict((k,b.get(k,0)) for k in (150,191)))
    if i==35850:ds.extend(q[j] for j in D6)
 scan.run(N,54121,visit);features=[]
 for i,(act,q,o,bs) in st.items():
    for branch in ([], [(150,0)],[(150,1)],[(191,0)],[(191,1)]):
        m=act
        for k,z in branch:m&=bs[k] if z else ~bs[k]
        if m.bit_count()<1300 or branch and act==m:continue
        if len({sum(int(bool((m&v).bit_count())) for v in ds)})!=1:continue
        bank=Basis();bank.add(m,('one',-1))
        for k,y in enumerate(q):bank.add(y&m,('q',k))
        for j in range(6):bank.add(ds[j]&m,('d',j))
        for a,b in itertools.combinations(range(6),2):
            v=ds[a]&ds[b]&m;sol=bank.sol(v)
            if sol is None:bank.add(v,('dd',a,b));continue
            wires=[z[1] for z in sol if z[0]=='q'];f=D[a]&D[b]
            for tag,*ids in sol:
                if tag=='d':f^=D[ids[0]]
                elif tag=='dd':f^=D[ids[0]]&D[ids[1]]
                elif tag=='one':f^=(1<<64)-1
            features.append([i,branch,wires,f,len(anf(f)),m.bit_count()/N])
 (H/'linfeatures.json').write_text(json.dumps(features));unique=defaultdict(list)
 for i,branch,wires,f,_,p in features:
    higher=tuple(z for z in anf(f) if z.bit_count()>1)
    if higher:unique[higher].append((i,branch,wires,p))
 print('features',len(unique),flush=True)
 for u,oc in unique.items():print(u,len(oc),min(oc,key=lambda z:len(z[2])),flush=True)
if __name__=='__main__':main()
