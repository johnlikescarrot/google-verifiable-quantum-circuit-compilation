#include <array>
#include <vector>
#include <cstdlib>
#include <cstdio>
#include <cstdint>
using U=uint64_t;
struct Basis{
 std::array<U,64> pivot{};
 void add(U x){while(x){auto i=63-__builtin_clzll(x);if(!pivot[i]){pivot[i]=x;return;} x^=pivot[i];}}
 U rem(U x){for(int i=63;i>=0;--i)if((x>>i)&1)x^=pivot[i];return x;}
};
int main(int argc,char**argv){
 U target=strtoull(argv[1],0,16);std::vector<U> w;for(int i=2;i<argc;i++)w.push_back(strtoull(argv[i],0,16));
 int n=1<<w.size();std::vector<U>s(n);for(int i=1;i<n;i++)s[i]=s[i&(i-1)]^w[__builtin_ctz(i)];
 std::vector<U> ps;std::vector<int> ab;
 for(int a=1;a<n;a++)for(int b=a+1;b<n;b++)if(b<(a^b)){ps.push_back(s[a]&s[b]);ab.push_back(a*n+b);}
 for(int d=1;d<n;d++){
  Basis B;B.add(~U(0));for(U x:w){B.add(x);B.add(x&s[d]);}
  std::array<U,256>L[8];for(int i=0;i<8;i++)for(int j=0;j<256;j++)L[i][j]=B.rem(U(j)<<(8*i));
  U want=B.rem(target);
  for(int neg=0;neg<2;neg++){U dd=neg?~s[d]:s[d];for(int j=0;j<int(ps.size());j++){
   U x=dd&ps[j];U r=0;for(int k=0;k<8;k++)r^=L[k][(x>>(8*k))&255];if(r==want){printf("HIT %d %d %d %d\n",ab[j]/n,ab[j]%n,d,neg);return 0;}
  }}
 }
 puts("none");
}
