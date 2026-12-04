// Exact conditional resynthesis of one affine basis point at a time.
// Fix four basis points. Each label containing the fifth point yields a
// GF(2) system linear in that point's two product offsets and effective R.
// Greedy whole-bank feasibility with rollback; optional bitwise repair.
#define main group_search_main
#include "special_group_search.cpp"
#undef main
using W=uint32_t;
struct Point{vector<int>a,b;W R=0;};
int main(int argc,char**argv){if(argc!=6)return 2;ifstream in(argv[1]);int B,N;in>>B>>N;V=2*N+30;if(V>=319||V%64==0)return 3;vector<W>t(B),live(B);for(auto&v:t)in>>v;for(auto&v:live)in>>v;array<W,5> rr{};for(int i=0;i<4;i++)in>>rr[i];vector<int> old(B);for(auto&v:old)in>>v;vector<Product>P(N);for(auto&v:P)in>>v.mask>>v.u>>v.v>>v.a>>v.b;if(!in)return 4;
 ifstream init(argv[5]);int prev,iter;init>>prev>>iter;for(auto&v:P)init>>v.u>>v.v;for(auto&v:rr)init>>v;if(!init)return 5;
 auto make=[&](int p){Point x;x.a.resize(N);x.b.resize(N);int q=p|16;for(int j=0;j<N;j++){x.a[j]=__builtin_parity(q&P[j].u);x.b[j]=__builtin_parity(q&P[j].v);}for(int j=0;j<5;j++)if(q>>j&1)x.R^=rr[j];return x;};
 array<Point,5>X;X[0]=make(0);for(int j=1;j<5;j++)X[j]=make(1<<(j-1));
 auto mix=[&](int m,const array<Point,5>&Y){Point x;x.a.resize(N);x.b.resize(N);for(int k=0;k<5;k++)if(m>>k&1){for(int j=0;j<N;j++){x.a[j]^=Y[k].a[j];x.b[j]^=Y[k].b[j];}x.R^=Y[k].R;}return x;};
 int mask[16];for(int p=0;p<16;p++)mask[p]=(p<<1)|(!__builtin_parity(p));
 auto predict=[&](const Point&x,int b){W v=x.R;for(int j=0;j<N;j++)if(((P[j].a[b]-'0')^x.a[j])&((P[j].b[b]-'0')^x.b[j]))v^=P[j].mask;return v;};
 auto scores=[&](const array<Point,5>&Y){vector<int>best(B,31),labels(B);for(int p=0;p<16;p++){auto x=mix(mask[p],Y);for(int b=0;b<B;b++){int e=__builtin_popcount((predict(x,b)^t[b])&live[b]);if(e<best[b]){best[b]=e;labels[b]=p;}}}return make_pair(best,labels);};
 auto sum=[&](const vector<int>&a){return accumulate(a.begin(),a.end(),0);};
 auto dump=[&](const array<Point,5>&Y,int step){auto [e,labels]=scores(Y);ofstream f(argv[4]);f<<sum(e)<<' '<<step<<'\n';for(int j=0;j<N;j++){int a=16*Y[0].a[j],b=16*Y[0].b[j];for(int k=1;k<5;k++){a|=(Y[k].a[j]^Y[0].a[j])<<(k-1);b|=(Y[k].b[j]^Y[0].b[j])<<(k-1);}f<<a<<' '<<b<<'\n';}for(int k=1;k<5;k++)f<<(Y[k].R^Y[0].R)<<' ';f<<Y[0].R<<'\n';for(auto p:labels)f<<p<<' ';f<<'\n';cerr<<"best "<<step<<" errors "<<sum(e)<<" exact banks "<<count(e.begin(),e.end(),0)<<'\n';};
 auto solve_point=[&](const Basis&E,mt19937_64&rng,bool randomize){Row x{};for(int j=0;j<V;j++){if(bit(E.rows[j],j)){int p=bit(E.rows[j],V);for(int w=0;w<5;w++)p^=__builtin_parityll(E.rows[j][w]&x[w]);if(p)flip(x,j);}else if(randomize&&(rng()&1))flip(x,j);}Point q;q.a.resize(N);q.b.resize(N);for(int j=0;j<N;j++){q.a[j]=bit(x,2*j);q.b[j]=bit(x,2*j+1);if(q.a[j]&&q.b[j])q.R^=P[j].mask;}for(int j=0;j<30;j++)if(bit(x,2*N+j))q.R^=W(1)<<j;return q;};
 mt19937_64 rng(stoull(argv[3]));int steps=stoi(argv[2]);auto [error,label]=scores(X);int best=sum(error),cur=best;if(best!=prev){cerr<<"input score mismatch "<<best<<' '<<prev<<'\n';return 6;}auto BX=X;dump(BX,0);vector<int>order(B);iota(order.begin(),order.end(),0);
 for(int it=1;it<=steps&&best;it++){if(it%50==0){X=BX;cur=best;}int k=rng()%5;vector<array<vector<Row>,16>>eq(B);vector<int>unchanged(B,31);array<Point,16>fixed;vector<int>moving;for(int p=0;p<16;p++){fixed[p]=mix(mask[p]&~(1<<k),X);if(mask[p]>>k&1)moving.push_back(p);else for(int b=0;b<B;b++)unchanged[b]=min(unchanged[b],__builtin_popcount((predict(fixed[p],b)^t[b])&live[b]));}
 for(int b=0;b<B;b++)for(int p:moving){auto&z=fixed[p];array<Row,30>r{};for(int j=0;j<30;j++)flip(r[j],2*N+j);W target=t[b]^predict(z,b);for(int j=0;j<N;j++){bool a=(P[j].a[b]-'0')^z.a[j],d=(P[j].b[b]-'0')^z.b[j];for(W m=P[j].mask;m;m&=m-1){int q=__builtin_ctz(m);if(d)flip(r[q],2*j);if(a)flip(r[q],2*j+1);}}for(int j=0;j<30;j++)if(live[b]>>j&1){if(target>>j&1)flip(r[j],V);eq[b][p].push_back(r[j]);}}
 auto [before,labels]=scores(X);shuffle(order.begin(),order.end(),rng);if(it%3==0)stable_sort(order.begin(),order.end(),[&](int a,int b){return before[a]<before[b];});if(it%3==1)stable_sort(order.begin(),order.end(),[&](int a,int b){return __builtin_popcount(live[a])/6<__builtin_popcount(live[b])/6;});
 Basis E;vector<int>selected(B,-1);for(int b:order){if(!unchanged[b])continue;auto choices=moving;shuffle(choices.begin(),choices.end(),rng);if(it%2==0){auto q=find(choices.begin(),choices.end(),labels[b]);if(q!=choices.end())iter_swap(q,choices.begin());}int n=E.used.size();int bestp=-1,rank=1000;for(int p:choices)if(E.append(eq[b][p])){int r=E.used.size();E.undo(n);if(r<rank){rank=r;bestp=p;}if(it%4!=0)break;}if(bestp>=0){if(!E.append(eq[b][bestp]))return 7;selected[b]=bestp;}
 else if(it%3!=0){ // exact row-level repair when no whole-bank choice is compatible
  vector<Row> bestrows;int bad=unchanged[b];for(int p:choices){auto rs=eq[b][p];shuffle(rs.begin(),rs.end(),rng);vector<Row>accepted;for(auto&r:rs)if(E.add(r))accepted.push_back(r);int e=int(rs.size()-accepted.size());E.undo(n);if(e<bad){bad=e;bestrows=move(accepted);}}if(!bestrows.empty()&&!E.append(bestrows))return 9;
 }}
 // Solve remaining unconstrained dimensions, then evaluate all labels.
 array<Point,5>Y=X;int next=100000;Point bestpoint;for(int attempt=0;attempt<8;attempt++){Y[k]=solve_point(E,rng,attempt>0);for(int b=0;b<B;b++)if(selected[b]>=0){auto q=mix(mask[selected[b]],Y);if((predict(q,b)^t[b])&live[b])return 8;}auto s=scores(Y);int v=sum(s.first);if(v<next){next=v;bestpoint=Y[k];}}Y[k]=bestpoint;
 if(next<=cur||rng()%35==0){X=Y;cur=next;}if(next<best){best=next;BX=Y;dump(BX,it);}if(it%100==0)cerr<<"trial "<<it<<" current "<<cur<<" best "<<best<<'\n';}
}
