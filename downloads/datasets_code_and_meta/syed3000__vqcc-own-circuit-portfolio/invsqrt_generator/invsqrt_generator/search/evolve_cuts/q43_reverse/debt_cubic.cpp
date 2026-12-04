#include <cstdint>
#include <cstdio>
#include <vector>
#include <array>
#include <unordered_map>
#include <random>
#include <algorithm>
using Word=uint64_t; constexpr int n=1792,w=n/64; using Vec=std::array<Word,w>;
static Vec piv[n],in[44]; static Word check[n],lut[n/8][256]; static std::mt19937_64 rng(390145);
static bool piv_used[n];
void add(Vec v){for(int k=w-1;k>=0;--k)while(v[k]){int p=k*64+63-__builtin_clzll(v[k]);if(!piv_used[p]){piv_used[p]=true;piv[p]=v;return;}for(int a=0;a<=k;++a)v[a]^=piv[p][a];}}
void init(){for(int p=0;p<n;++p){if(!piv_used[p])check[p]=rng();else{Word s=0;for(int a=0;a<=p/64;++a){Word h=piv[p][a];if(a==p/64)h^=Word(1)<<(p%64);while(h){s^=check[a*64+__builtin_ctzll(h)];h&=h-1;}}check[p]=s;}}
for(int p=0;p<n/8;p++)for(int m=1;m<256;m++)lut[p][m]=lut[p][m&(m-1)]^check[p*8+__builtin_ctz(m)];}
Word projection(const Vec&v){Word s=0;auto bytes=(const unsigned char*)v.data();for(int p=0;p<n/8;++p)s^=lut[p][bytes[p]];return s;}
struct Cube{int a,b,c;};
int main(){if(fread(in,sizeof(in),1,stdin)!=1)return 2;Vec t;t.fill(~Word(0));add(t);for(int a=0;a<43;++a){add(in[a]);for(int b=0;b<a;++b){for(int k=0;k<w;++k)t[k]=in[a][k]&in[b][k];add(t);}}init();const Word tar=projection(in[43]);if(!tar){puts("[]");return 0;}std::unordered_map<Word,Cube> cubes;static Word mat[43][43][43];for(int a=0;a<43;++a)for(int b=0;b<a;++b)for(int c=0;c<b;++c){for(int k=0;k<w;++k)t[k]=in[a][k]&in[b][k]&in[c][k];Word s=projection(t);mat[a][b][c]=s;if(!s)continue;if(s==tar){printf("[[%d,%d,%d]]\n",a,b,c);return 0;}auto it=cubes.find(s^tar);if(it!=cubes.end()){auto d=it->second;printf("[[%d,%d,%d],[%d,%d,%d]]\n",a,b,c,d.a,d.b,d.c);return 0;}cubes.emplace(s,Cube{a,b,c});}
for(int a=0;a<43;++a)for(int b=0;b<a;++b){Word vs[64]={},cs[64]={};for(int c=0;c<43;++c){if(c==a||c==b)continue;int x[]={a,b,c};std::sort(x,x+3);Word s=mat[x[2]][x[1]][x[0]],co=Word(1)<<c;while(s){int p=63-__builtin_clzll(s);if(!vs[p]){vs[p]=s;cs[p]=co;break;}s^=vs[p];co^=cs[p];}}Word s=tar,co=0;while(s){int p=63-__builtin_clzll(s);if(!vs[p])break;s^=vs[p];co^=cs[p];}if(!s){printf("[[%d,%d",a,b);while(co){printf(",%d",__builtin_ctzll(co));co&=co-1;}puts("]]");return 0;}}return 0;}
