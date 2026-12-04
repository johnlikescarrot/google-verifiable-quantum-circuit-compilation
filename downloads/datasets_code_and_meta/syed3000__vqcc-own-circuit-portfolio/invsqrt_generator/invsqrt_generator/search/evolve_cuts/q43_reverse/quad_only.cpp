#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
static constexpr int N=1152,W=N/64;using V=std::array<uint64_t,W>;static V in[44],basis[N];static bool used[N];
static bool add(V v,bool install){for(int k=W-1;k>=0;--k){while(v[k]){int p=64*k+63-__builtin_clzll(v[k]);if(!used[p]){if(install){basis[p]=v;used[p]=1;}return false;}for(int j=0;j<=k;++j)v[j]^=basis[p][j];}}return true;}
int main(){while(fread(in,sizeof(in),1,stdin)==1){memset(used,0,sizeof(used));V v;v.fill(~uint64_t(0));add(v,1);for(int a=0;a<43;++a){add(in[a],1);for(int b=0;b<a;++b){for(int w=0;w<W;++w)v[w]=in[a][w]&in[b][w];add(v,1);}}putchar(add(in[43],0)?'1':'0');fflush(stdout);}return 0;}
