from pathlib import Path
import sys,json,itertools
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'phase_agent'))
from search import trace,ops,span
def scan(n):
    snaps,zz=trace(n,1041)
    V={v['row']:v for v in json.loads((HERE/'virtual.json').read_text())}
    G={}
    for i in [*V.keys(),*zz]:
        q,cm,sc,guard=snaps[i]
        if i in V:
            v=V[i];a=q[v['a']];b=q[v['b']];c=cm if v['constant'] else 0
            for j in v['L']:c^=q[j]
        else: a,b,c=[q[j] for j in ops[i].qs]
        G[i]=((a,b,c),cm,guard)
    hits=[]
    for i,j in itertools.combinations(sorted(G),2):
        if i not in V and j not in V:continue
        x,co,gu=G[i];y,co2,gu2=G[j];act=co&co2
        if act.bit_count()<100:continue
        if set(span([act,vv[0]&act,vv[1]&act,vv[2]&act]) for vv in []): pass
        A=set(span([act]+[v&act for v in x]))
        B=set(span([act]+[v&act for v in y]))
        if len(A&B)>=8:
            hits.append(dict(i=i,j=j,p=act.bit_count()/n,known=max((x[1] for x in gu2),default=0)<i))
    print(hits)
    (HERE/'merge.json').write_text(json.dumps(hits))
if __name__=='__main__':scan(16384)
