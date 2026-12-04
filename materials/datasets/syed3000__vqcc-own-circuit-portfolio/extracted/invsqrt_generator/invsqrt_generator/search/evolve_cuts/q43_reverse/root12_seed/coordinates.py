from cubesolve import *
def query():
    T,F=collect_all({26015,28376,28566});q=T[28376][0]
    H=T[26015][0][35];base={7:H,35:q[7],30:q[30],32:q[32],15:q[15],14:q[14],12:q[12]}
    # H goes on q7 and B on q35 in the retained representation.
    core={j:q[j]for j in [0,9,10,16,17,18,20,21,27,28,29,31,33,37,38,39]}
    highcore={j:q[j]for j in [9,10,20,28,31,33]}
    for pos in base:
      # Given some combinations of retained values XORed with the discarded value, can the erased coordinate be reconstructed cheaply?
      other=[j for j in base if j!=pos]
      found=[]
      for mask in range(1<<len(other)):
        keep={j:base[j]^(base[pos]if mask>>z&1 else 0) for z,j in enumerate(other)}
        for group,controls in enumerate([highcore,core]):
         B=basis({**controls,**keep},F);s=B.sol(base[pos])
         if s is not None:
            out=decompose(s);found.append((len(out['pairs']),mask,group,out));break
      if not found:print('coordinate',pos,'no quadratic',flush=True);continue
      best=min(found,key=lambda o:(o[0],o[1].bit_count()))
      print('coordinate',pos,'best',best,flush=True)
if __name__=='__main__':query()
