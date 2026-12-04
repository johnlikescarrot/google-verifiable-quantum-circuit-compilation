from root_chart import *
b,nt,t,ops,_,out=derive(3)
if "inverse" in sys.argv:
 b=C([b.g[0]]+out)
nwords=3
def fmt(x):return ' '.join(str((x>>(64*i))&((1<<64)-1))for i in range(nwords))
print(len(b.g),len(t.g),len(ops))
for v in b.g+t.g:print(fmt(v))
for z in ops:print(z[0],*map(fmt,z[1:]))
