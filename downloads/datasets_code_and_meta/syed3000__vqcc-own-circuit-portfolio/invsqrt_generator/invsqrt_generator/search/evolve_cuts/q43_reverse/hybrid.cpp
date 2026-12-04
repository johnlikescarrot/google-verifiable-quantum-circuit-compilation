#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <unordered_map>
struct Solver {
 int n,w,allow; std::unordered_map<uint64_t,float> memo;static constexpr float bad=1024;
 static int pop(int a){return __builtin_popcount(a);}
 float get(int t,int L,int D,int M,int budget){
   int available=1|L|(L<<1); D &= ~available;
   for(int b=D&M; b;){int k=1<<(31-__builtin_clz(b));D^=k|(k>>1);D&=~available;b=D&M;}
   M &= ~(1|(L<<1)); // free completion if the predecessor of any distorted position is already on a wire
   if(t==n && !D&&!L&&!M)return 0;
   uint64_t key=L+(uint64_t(D)<<n)+(uint64_t(M)<<(2*n))+(uint64_t(t)<<(3*n))+(uint64_t(budget)<<(3*n+4));
   if(auto it=memo.find(key);it!=memo.end())return it->second;
   float best=bad;int k=1<<t,prev=k>>1;
   if(t<n && (!t||(prev&L))){
      if(pop(L)<w)best=get(t+1,t+1==n?L:L|k,D,M,budget);
      if(t && (allow&k))best=std::min(best,get(t+1,(L^prev)|k,D,M|k,budget));
   }
   for(int bb=L;bb;bb&=bb-1){int k=bb&-bb,A=L^k;
      if(k==1||(A&(k>>1)))best=std::min(best,get(t,A,D,M,budget));
      else {float z=get(t,A,D,M,budget);if(z*.5f<best)best=std::min(best,(z+get(t,A,D^k,M,budget))*.5f);}
   }
   if(budget>0){
      if(pop(L)<w){int opts=(1|(L<<1))&~L&((1<<t)-1);if(t==n)opts&=~(1<<(n-1));
         for(int bb=opts;bb;bb&=bb-1){int k=bb&-bb;if(t==n && !((D|M)&~(k-1)))continue;
             best=std::min(best,1+get(t,L|k,D,M,budget-1));}}
      for(int bb=M&L;bb;bb&=bb-1){int k=bb&-bb;best=std::min(best,1+get(t,(L^k)|(k>>1),D,M^k,budget-1));}
   }
   memo.emplace(key,best);return best;
 }
};
int main(int argc,char**argv){Solver s;s.n=atoi(argv[1]);s.w=atoi(argv[2]);int b=atoi(argv[3]);s.allow=atoi(argv[4]);
 auto v=s.get(0,0,0,0,b);std::cout<<s.n<<" "<<s.w<<" "<<b<<" "<<s.allow<<" cost "<<v<<" states "<<s.memo.size()<<std::endl;}
