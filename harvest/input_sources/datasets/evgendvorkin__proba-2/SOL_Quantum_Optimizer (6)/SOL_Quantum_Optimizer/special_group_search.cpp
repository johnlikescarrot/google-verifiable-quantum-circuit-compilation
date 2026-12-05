// Exact group consistency for the special-column model; each group shares
// product offsets and an arbitrary output offset. Does not enforce the
// cross-group affine label constraints, so successful groups are partial results.
#include <array>
#include <algorithm>
#include <iostream>
#include <fstream>
#include <vector>
#include <random>
#include <numeric>
#include <set>
#include <chrono>
using namespace std;
using U=uint64_t; using Row=array<U,5>;
int V;
void flip(Row& r,int i){r[i/64]^=U(1)<<(i%64);}
bool bit(const Row&r,int i){return (r[i/64]>>(i%64))&1;}
struct Basis{
 array<Row,320> rows{}; vector<int> used;
 bool add(Row r){for(int w=V/64;w>=0;w--){U x=r[w];if(w==V/64)x&=(U(1)<<(V%64))-1;while(x){int j=63-__builtin_clzll(x),p=w*64+j;if(!bit(rows[p],p)){rows[p]=r;used.push_back(p);return true;}for(int i=0;i<=w;i++)r[i]^=rows[p][i]; // RHS can be in a higher word!
 // The RHS bit is the only possible nonzero above pivot word.
 if(w<V/64)r[V/64]^=rows[p][V/64];
 x=r[w];if(w==V/64)x&=(U(1)<<(V%64))-1;
 }}return !bit(r,V);}
 void undo(int n){while((int)used.size()>n){rows[used.back()]={};used.pop_back();}}
 bool append(const vector<Row>&rs){int n=used.size();for(auto&r:rs)if(!add(r)){undo(n);return false;}return true;}
 Row solve()const{Row x{};for(int j=0;j<V;j++)if(bit(rows[j],j)){int par=bit(rows[j],V);for(int w=0;w<5;w++)par^=__builtin_parityll(rows[j][w]&x[w]);if(par)flip(x,j);}return x;}
};
struct Product{unsigned mask;int u,v;string a,b;};
int main(int argc,char**argv){if(argc<5)return 2;ifstream in(argv[1]);int B,N;in>>B>>N;V=2*N+30;if(V>=319||V%64==0)return 3;vector<unsigned> t(B),live(B);for(auto&x:t)in>>x;for(auto&x:live)in>>x;array<unsigned,4> R;for(auto&x:R)in>>x;vector<int> old(B);for(auto&x:old)in>>x;vector<Product>P(N);for(auto&x:P)in>>x.mask>>x.u>>x.v>>x.a>>x.b;if(!in)return 4;
 vector<vector<Row>> eq(B);for(int b=0;b<B;b++){array<Row,30> r{};for(int j=0;j<30;j++)flip(r[j],2*N+j);unsigned target=t[b];for(int j=0;j<N;j++){auto&p=P[j];bool a=p.a[b]=='1',c=p.b[b]=='1';if(a&&c)target^=p.mask;for(unsigned m=p.mask;m;m&=m-1){int i=__builtin_ctz(m);if(c)flip(r[i],2*j);if(a)flip(r[i],2*j+1);}}for(int j=0;j<30;j++)if(live[b]>>j&1){if(target>>j&1)flip(r[j],V);eq[b].push_back(r[j]);}}
 // Unit test: build planted consistent systems using known random assignments.
 mt19937_64 rng(stoull(argv[3]));for(int z=0;z<100;z++){Row x{};for(int j=0;j<V;j++)if(rng()&1)flip(x,j);Basis E;vector<Row> rs;for(int j=0;j<500;j++){Row r{};for(int k=0;k<V;k++)if(rng()%8==0)flip(r,k);int s=0;for(int w=0;w<5;w++)s^=__builtin_parityll(r[w]&x[w]);if(s)flip(r,V);rs.push_back(r);}if(!E.append(rs))return 5;auto y=E.solve();for(auto&r:rs){int s=bit(r,V);for(int w=0;w<5;w++)s^=__builtin_parityll(r[w]&y[w]);if(s)return 6;}auto r=rs[0];flip(r,V);if(E.append(vector<Row>{r}))return 7;}
 cerr<<"unit tests PASS; vars "<<V<<'\n';ofstream out(argv[4]);set<vector<int>> seen;vector<int> order(B);iota(order.begin(),order.end(),0);int goal=15;for(int a=5;a<argc;a++){int b=stoi(argv[a]);if(b<0)goal=-b;else order.erase(remove(order.begin(),order.end(),b),order.end());}long long tries=stoll(argv[2]),accepted=0;int best=0;vector<long long> hist(B+1);auto start=chrono::steady_clock::now();
 for(long long k=0;k<tries;k++){Basis E;vector<int> g;shuffle(order.begin(),order.end(),rng); // diversify, with occasional bias to banks with many free bits
 if(k%3==0)stable_sort(order.begin(),order.end(),[&](int a,int b){return eq[a].size()/6<eq[b].size()/6;});
 for(int b:order)if(E.append(eq[b])){g.push_back(b);if(g.size()==goal)break;}
 hist[g.size()]++;if((int)g.size()>best){best=g.size();cerr<<"best group "<<best<<" trial "<<k<<" rank "<<E.used.size()<<'\n';}
 if(g.size()==goal){sort(g.begin(),g.end());if(!seen.insert(g).second)continue;auto x=E.solve();for(int b:g)for(auto&r:eq[b]){int p=bit(r,V);for(int w=0;w<5;w++)p^=__builtin_parityll(r[w]&x[w]);if(p)return 8;}out<<E.used.size();for(int b:g)out<<' '<<b;out<<" : ";for(int j=0;j<V;j++)out<<bit(x,j);out<<'\n';out.flush();accepted++;}
 if((k+1)%1000==0)cerr<<"trials "<<k+1<<" accepted "<<accepted<<" sec "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<'\n';}
 cerr<<"hist ";for(int j=0;j<=B;j++)if(hist[j])cerr<<j<<':'<<hist[j]<<' ';cerr<<'\n';return 0;}
