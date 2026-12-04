from quarter import *
def test(records,N,dist):
    snaps,z=trace(N,303)
    for v in records:
        i=v['row'];a=v['a'];b=v['b'];q,cm,_,guard=snaps[i];first=max((t for _,t in guard),default=0)
        l=cm if v['constant'] else 0
        for k in v['L']:l^=q[k]
        goal=q[a]&q[b]&l&cm;qb=[u&cm for u in q]
        if cm.bit_count()<1200:continue
        signs=Basis();lift=Lift(signs);signs.add(cm,('neg',i))
        for k,x in enumerate(qb):signs.add(x,('z',i,k))
        for k,h in combinations(range(43),2):signs.add(qb[k]&qb[h],('cz',i,k,h))
        for k,x in enumerate(qb):lift.add(x,0,('s',i,k))
        cs=[]
        cand=[j for j,(_,act,_,g) in snaps.items() if not i<=j<=v['stop'] and j>=first and abs(j-i)<=dist and ops[j].name!='CCZ' and not(8400<=j<=9500) and cm&~act==0]
        for j in sorted(cand,key=lambda k:abs(k-i)):
            p,act,_,_=snaps[j];prod,t,other=gatevec(ops[j],p);prod&=cm
            for k in range(43):
                if k==t:continue
                d=p[k] if k!=other else p[k]^p[t]
                signs.add(prod&d,('cross',j,k))
            for k in range(43):lift.add(p[k]&cm,0,('s',j,k))
            lift.add(prod,prod&p[t],('d',j))
            cs.append((prod&p[t],('threeT',j)))
        sol=signs.sol(goal)
        if sol is not None:print('FREE',i,str(sol)[:600],flush=True)
        else:
            for tv,tg in cs:
                sol=signs.sol(goal^tv)
                if sol is not None:
                    print('THREET',i,tg,str(sol)[:400],flush=True);break
if __name__=='__main__':test(json.loads((root/'fusion43_cuts/carry_agent/virtual.json').read_text()),int(sys.argv[1]),int(sys.argv[2]))
