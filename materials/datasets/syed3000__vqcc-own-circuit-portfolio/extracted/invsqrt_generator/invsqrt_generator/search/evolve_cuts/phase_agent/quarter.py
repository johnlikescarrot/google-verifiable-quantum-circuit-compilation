from general import *
class Lift:
    def __init__(self,b):self.p={};self.b=b
    def add(self,x,h,src):
        before=x
        refs=[]
        while x and (p:=x.bit_length()) in self.p:
            y,k,s=self.p[p];h^=k^(x&y);x^=y;refs.append(s)
        if x:self.p[x.bit_length()]=(x,h,(src,tuple(refs)))
        else:self.b.add(h,('snull',src,tuple(refs)))
def scan(N,seed,dist):
    snaps,z=trace(N,seed)
    for i in z:
        q,cm,_,guard=snaps[i];first=max((t for _,t in guard),default=0)
        if cm.bit_count()<1600:continue
        a,b,c=ops[i].qs;goal=q[a]&q[b]&q[c]&cm
        qb=[v&cm for v in q]; signs=Basis(); lift=Lift(signs)
        signs.add(cm,('neg',i))
        for j,x in enumerate(qb):signs.add(x,('z',i,j))
        for j,k in combinations(range(43),2):signs.add(qb[j]&qb[k],('cz',i,j,k))
        if signs.sol(goal) is not None:continue
        for j,x in enumerate(qb):lift.add(x,0,('single',i,j))
        cs=[]
        cand=[j for j,(_,act,_,g) in snaps.items() if j!=i and j>=first and abs(j-i)<=dist and ops[j].name!='CCZ' and not(8400<=j<=9500) and cm&~act==0]
        cand.sort(key=lambda j:abs(j-i))
        for j in cand:
            p,act,_,_=snaps[j];pay,t,other=gatevec(ops[j],p);pay&=cm
            for k in range(43):
                if k==t:continue
                d=p[k] if k!=other else p[k]^p[t]
                signs.add(pay&d,('cross',j,k))
            # add physical S phases on current wires and CCX target before/after
            for k in range(43):
                v=p[k]&cm;lift.add(v,0,('single',j,k))
            lift.add(pay,pay&p[t],('delta',j))
            sol=signs.sol(goal)
            if sol is not None:
                print('QUARTER',i,j,len(sol),flush=True)
                Path(__file__).with_name(f'quarter_{i}.json').write_text(json.dumps(sol));break
if __name__=='__main__':scan(*map(int,sys.argv[1:]))
