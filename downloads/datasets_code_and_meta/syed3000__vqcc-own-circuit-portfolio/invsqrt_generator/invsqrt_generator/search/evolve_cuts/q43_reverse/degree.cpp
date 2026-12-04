#include <array>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <algorithm>
constexpr int n=16384,W=n/64;using Bits=std::array<uint64_t,W>;static Bits V[44],P[n];static bool used[n];int rank=0;
bool add(Bits x,bool insert){for(int k=W-1;k>=0;--k)while(x[k]){int p=64*k+63-__builtin_clzll(x[k]);if(!used[p]){if(insert){P[p]=x;used[p]=1;++rank;}return true;}for(int l=0;l<=k;++l)x[l]^=P[p][l];}return false;}
int main(){if(fread(V,sizeof(V),1,stdin)!=1)return 1;Bits t;t.fill(~uint64_t(0));add(t,1);for(int j=0;j<43;++j){add(V[j],1);for(int k=0;k<j;++k){for(int h=0;h<W;++h)t[h]=V[j][h]&V[k][h];add(t,1);}}
printf("degree 2 rank %d residual %d\n",rank,add(V[43],0));for(int a=0;a<43;++a)for(int b=0;b<a;++b)for(int c=0;c<b;++c){for(int h=0;h<W;++h)t[h]=V[a][h]&V[b][h]&V[c][h];add(t,1);}printf("degree 3 rank %d residual %d\n",rank,add(V[43],0));}
