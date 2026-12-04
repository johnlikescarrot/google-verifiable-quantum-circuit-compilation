from retained import *
def dag(lo,hi):
    lines=scan.SRC.read_text().splitlines(); terms=[1<<i for i in range(43)];ONE=1<<43;U=44;M={};P=[]
    for row in range(lo,hi):
        o=scan.parse_line(lines[row-1])
        if o is None:continue
        j=o.qs
        if o.name=='X':terms[j[0]]^=ONE
        elif o.name=='CX':terms[j[1]]^=terms[j[0]]
        elif o.name=='CCX':
            P.append(dict(row=row, operands=[terms[j[0]],terms[j[1]]],target=j[2]));terms[j[2]]^=1<<(U+len(P)-1)
        elif o.name=='HMR':M[o.bs[0]]=terms[j[0]];terms[j[0]]=0
    for i,term in enumerate(P):
        print(i,term['row'],'depends',[[a for a in range(i)if op>>(U+a)&1] for op in term['operands']], 'outputs',[j for j,k in enumerate(terms)if k>>(U+i)&1],'h', [m for m,k in M.items()if k>>(U+i)&1])
if __name__=='__main__':dag(3674,3786);dag(28174,28362)
