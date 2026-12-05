// Search five affine-independent label certificates; all 16 affine XOR
// combinations are evaluated on every bank. Emits a real search checkpoint
// in the same coefficient format as special_check.py, not a circuit.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <vector>
#include <cmath>
using namespace std;using U=uint64_t;using W=uint32_t;
struct Product{W mask;int u,v;string a,b;};
struct Cert{array<U,3>a{},b{};W R=0;vector<W> pred;};
int main(int argc,char**argv){if(argc<6)return 2;ifstream in(argv[1]);int B,N;in>>B>>N;vector<W> t(B),live(B),base(B);for(auto&v:t)in>>v;for(auto&v:live)in>>v;array<W,4> r0;for(auto&v:r0)in>>v;vector<int> old(B);for(auto&v:old)in>>v;vector<Product>P(N);for(auto&v:P)in>>v.mask>>v.u>>v.v>>v.a>>v.b;if(!in||N>192)return 3;
 for(int b=0;b<B;b++)for(auto&p:P)if(p.a[b]=='1'&&p.b[b]=='1')base[b]^=p.mask;
 vector<Cert>C;set<string> seen;for(int z=5;z<argc;z++){ifstream f(argv[z]);string s;while(getline(f,s)){auto sep=s.find(':');if(sep==string::npos)return 4;istringstream a(s.substr(0,sep)),b(s.substr(sep+1));int rank;vector<int>g;int x;a>>rank;while(a>>x)g.push_back(x);string bits;b>>bits;if((int)bits.size()!=2*N+30)return 5;if(!seen.insert(bits).second)continue;Cert c;W offset=0,quad=0;for(int j=0;j<N;j++){bool u=bits[2*j]=='1',v=bits[2*j+1]=='1';if(u)c.a[j/64]|=U(1)<<(j%64);if(v)c.b[j/64]|=U(1)<<(j%64);if(u&&v)quad^=P[j].mask;}for(int j=0;j<30;j++)if(bits[2*N+j]=='1')offset^=W(1)<<j;c.R=offset^quad;c.pred=base;for(int k=0;k<B;k++){c.pred[k]^=offset;for(int j=0;j<N;j++)if(((bits[2*j]=='1')&&(P[j].b[k]=='1'))^((bits[2*j+1]=='1')&&(P[j].a[k]=='1')))c.pred[k]^=P[j].mask;}for(int k:g)if((c.pred[k]^t[k])&live[k])return 6;C.push_back(move(c));}}
 int G=C.size();cerr<<"validated certificates "<<G<<'\n';if(G<5)return 7;vector<W> cross(size_t(G)*G);for(int i=0;i<G;i++)for(int j=0;j<i;j++){W v=0;for(int w=0;w<3;w++){U m=(C[i].a[w]&C[j].b[w])^(C[i].b[w]&C[j].a[w]);while(m){int k=64*w+__builtin_ctzll(m);m&=m-1;v^=P[k].mask;}}cross[size_t(i)*G+j]=cross[size_t(j)*G+i]=v;}
 vector<int> labs(B);auto cost=[&](array<int,5>ids,bool save=false){vector<int> best(B,31);for(int p=0;p<16;p++){int m=p<<1;if(!__builtin_parity(p))m|=1;int q[5],n=0;W c=0;for(int a=0;a<5;a++)if(m>>a&1){for(int b=0;b<n;b++)c^=cross[size_t(ids[a])*G+q[b]];q[n++]=ids[a];}for(int b=0;b<B;b++){W x=c^t[b];for(int j=0;j<n;j++)x^=C[q[j]].pred[b];int e=__builtin_popcount(x&live[b]);if(e<best[b]){best[b]=e;if(save)labs[b]=p;}}}int sum=0,zero=0;for(int x:best){sum+=x;zero+=x==0;}return pair<int,int>{sum,zero};};
 auto dump=[&](array<int,5> ids,int i){auto [v,z]=cost(ids,true);ofstream f(argv[4]);f<<v<<' '<<i<<'\n';for(int j=0;j<N;j++){int a=0,b=0;auto A=[&](int i){return (C[ids[i]].a[j/64]>>(j%64))&1;};auto D=[&](int i){return (C[ids[i]].b[j/64]>>(j%64))&1;};a=A(0)*16;b=D(0)*16;for(int k=0;k<4;k++){a|=(A(0)^A(k+1))<<k;b|=(D(0)^D(k+1))<<k;}f<<a<<' '<<b<<'\n';}for(int k=1;k<5;k++)f<<(C[ids[0]].R^C[ids[k]].R)<<' ';f<<C[ids[0]].R<<'\n';for(int p:labs)f<<p<<' ';f<<'\n';cerr<<"best "<<i<<" errors "<<v<<" exact banks "<<z<<'\n';};
 mt19937_64 rng(stoull(argv[3]));int steps=stoi(argv[2]);array<int,5>ids,bi;for(auto&x:ids)x=rng()%G;int cur=cost(ids).first,best=cur;bi=ids;dump(bi,0);for(int i=1;i<=steps&&best;i++){if(i%2500==0){ids=bi;cur=best;}auto q=ids;q[rng()%5]=rng()%G;if(rng()%20==0)q[rng()%5]=rng()%G;int next=cost(q).first;double T=0.1+5.0*(1-(i%2500)/2500.0);if(next<=cur||generate_canonical<double,32>(rng)<exp((cur-next)/T)){ids=q;cur=next;}if(cur<best){best=cur;bi=ids;dump(bi,i);}}}
