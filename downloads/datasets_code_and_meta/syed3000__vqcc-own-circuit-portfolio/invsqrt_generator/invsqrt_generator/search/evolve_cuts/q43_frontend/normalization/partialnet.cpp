#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
using namespace std;using U=uint64_t;
struct G{int a,b;bool operator==(const G&)const=default;};
U step(U s,G g){int i=4*g.a,j=4*g.b;U z=((s>>i)^(s>>j))&15;return s^(z<<i)^(z<<j);}
struct Solver{
 int n;array<U,1024>v,z;array<U,2048>keys{};array<int,2048>stamp{};array<int,2048>code;int epoch=0;
 inline int hash(U s){s^=s>>23;s*=UINT64_C(0x2127599bf4325c37);return (s^(s>>47))&2047;}
 bool one(const vector<G>&g,int k,int &path){
   ++epoch;size_t mid=g.size()/2,sa=1,sb=1;U src=0;
   for(int t=0;t<n-k;++t)src|=U(t+1)<<(4*t);
   v[0]=src;z[0]=src<<(4*k);
   for(size_t i=0;i<mid;++i){for(size_t j=0;j<sa;++j)v[sa+j]=step(v[j],g[i]);sa*=2;}
   for(size_t i=g.size();i>mid;--i){for(size_t j=0;j<sb;++j)z[sb+j]=step(z[j],g[i-1]);sb*=2;}
   for(int i=0;i<(int)sa;++i){U t=v[i];int h=hash(t);while(stamp[h]==epoch &&keys[h]!=t)h=(h+1)&2047;keys[h]=t;stamp[h]=epoch;code[h]=i;}
   for(int j=0;j<(int)sb;++j){U t=z[j];int h=hash(t);while(stamp[h]==epoch){
      if(keys[h]==t){path=code[h];for(int i=0;i<int(g.size()-mid);++i)if((j>>i)&1)path|=1<<(g.size()-i-1);return true;}h=(h+1)&2047;
   }}
   return false;
 }
 bool all(const vector<G>&g){
   vector<int>p(n);for(int k=1;k<n;++k)if(!one(g,k,p[k]))return false;
   cout<<"SOLUTION "<<n<<" gates";for(auto q:g)cout<<" "<<q.a<<","<<q.b;cout<<" codes";for(auto k:p)cout<<" "<<k;cout<<endl;return true;
 }
};
int main(int argc,char**argv){
 int n=argc>1?atoi(argv[1]):10,depth=argc>2?atoi(argv[2]):1,orders=argc>3?atoi(argv[3]):24;
 Solver test{n};vector<G>all;for(int i=0;i<n;++i)for(int j=i+1;j<n;++j)all.push_back({i,j});
 vector<int>layers={1,2,4,8};int o=0;uint64_t tested=0;
 do{
   if(o++>=orders)break;vector<G>native;
   for(auto d:layers)for(int i=0;i<n;++i)if(!(i&d)&&i+d<n)native.push_back({i,i+d});
   for(int del=0;del<int(native.size());++del){auto seq=native;seq.erase(seq.begin()+del);
    auto rec=[&](auto&&self,int start,int budget)->bool{
      if(!budget){++tested;return test.all(seq);}
      for(int i=start;i<int(seq.size());++i){auto old=seq[i];for(auto q:all){
        if(q==old)continue;seq[i]=q;if(self(self,i+1,budget-1))return true;
      }seq[i]=old;}return false;
    };
    for(int d=0;d<=depth;++d)if(rec(rec,0,d))return 0;
   }
   cout<<"order "<<o<<" tests "<<tested<<endl;
 }while(next_permutation(layers.begin(),layers.end()));
}
