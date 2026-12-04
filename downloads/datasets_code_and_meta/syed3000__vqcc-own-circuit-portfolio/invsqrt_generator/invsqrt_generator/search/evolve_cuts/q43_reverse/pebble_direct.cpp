#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <unordered_map>
struct Solver {
 int n,w,limit; std::unordered_map<uint64_t,float> memo; float bad=1024;
 inline int count(int bits){return __builtin_popcount(bits);}
 float get(int t,int L,int D,int budget) {
   D &= ~(L | (L<<1) | 1); // live carry, or its predecessor, pays its phase for free
   if(t==n && !D && !L) return 0;
   uint64_t key=L+(uint64_t(D)<<n)+(uint64_t(t)<<(2*n))+(uint64_t(budget)<<(2*n+4));
   if(auto it=memo.find(key);it!=memo.end())return it->second;
   float best=bad;
   if(t<n && (t==0 || (L&(1<<(t-1)))) && count(L)<w) {
      int L1=t+1==n?L:(L|(1<<t));
      best=get(t+1,L1,D,budget);
   }
   for(int bb=L;bb;bb&=bb-1){
      int k=bb&-bb, after=L^k;
      if(k==1||(after&(k>>1)))best=std::min(best,get(t,after,D,budget));
      else {
         float z=get(t,after,D,budget);
         if(z*.5f < best)best=std::min(best,(z+get(t,after,D|k,budget))*.5f);
      }
   }
   if(budget>0){
     int native=(L<<2)|2;
     for(int a=D&native;a;a&=a-1){
        int k=a&-a;
        best=std::min(best,1+get(t,L,D^k,budget-1));
     }
   }
   if(budget>0&&count(L)<w){
      int opts=(1|(L<<1))&~L&((1<<t)-1);
      if(t==n)opts&=~(1<<(n-1));
      for(int bb=opts;bb;bb&=bb-1){
         int k=bb&-bb;
         // Unproductive prefixes far above any debt or broken frontier can be omitted.
         if(t==n && !(D & ~(k-1)))continue;
         best=std::min(best,1+get(t,L|k,D,budget-1));
      }
   }
   memo.emplace(key,best);return best;
 }
};
int main(int argc,char**argv){
 Solver s;s.n=atoi(argv[1]);s.w=atoi(argv[2]);s.limit=atoi(argv[3]);
 std::cout<<s.get(0,0,0,s.limit)<<" states "<<s.memo.size()<<std::endl;
}
