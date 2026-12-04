"""Identify retirable quadratic helper combinations in the post-seed HMR bank."""
from retained import *
P=scan.SRC.read_text().splitlines();GATES=(28382,28428,28452,28523,28572,28587,28610,28618,28636,28693,28718)
def execute(q,lo,hi,masks,flip,cls):
    q=q.copy()
    for r in range(lo,hi):
        o=scan.parse_line(P[r-1]);j=o.qs
        if o.name=='CX':q[j[1]]^=q[j[0]]
        elif o.name=='X':q[j[0]]^=flip
        elif o.name=='SWAP':q[j[1]],q[j[0]]=q[j[0]],q[j[1]]
        elif o.name=='CCX':q[j[2]]^=(q[j[0]]&q[j[1]])^(masks.get(r,0))
        elif o.name=='HMR':q[j[0]]=0
    return q
def run():
    rs=list(GATES)+[28376,28633,28697,28719,28732];t,F=collect_all(set(rs));q,cl=t[28376]
    print('start zero',[j for j,v in enumerate(q)if v==0]);print('end zero',[j for j,v in enumerate(t[28732][0])if v==0])
    for boundary in [28633,28697,28719,28732]:
        nom=execute(q,28376,boundary,{},F,cl);assert nom==t[boundary][0]
        good={}
        for d in range(1,16):
            pert=execute(q,28376,boundary,{row:F for i,row in enumerate(GATES[:4])if d>>i&1},F,cl)
            diff=[j for j,(u,v) in enumerate(zip(pert,nom))if u!=v]
            good[d]=diff
        print(boundary,good)
if __name__=='__main__':run()
