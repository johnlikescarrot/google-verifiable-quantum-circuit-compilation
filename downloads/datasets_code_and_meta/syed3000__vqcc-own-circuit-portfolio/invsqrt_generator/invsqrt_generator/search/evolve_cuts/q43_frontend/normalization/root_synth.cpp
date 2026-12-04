#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <set>
#include <vector>
using namespace std;using U=uint64_t;
struct V{
 array<U,3>w{};
 V operator^(const V&v)const{return {{w[0]^v.w[0],w[1]^v.w[1],w[2]^v.w[2]}};}
 V operator&(const V&v)const{return {{w[0]&v.w[0],w[1]&v.w[1],w[2]&v.w[2]}};}
 bool operator==(const V&)const=default;auto operator<=>(const V&)const=default;
 int top()const{for(int i=2;i>=0;--i)if(w[i])return i*64+63-countl_zero(w[i]);return -1;}
 bool bit(int i)const{return w[i/64]>>(i%64)&1;}
};
istream&operator>>(istream&in,V&v){return in>>v.w[0]>>v.w[1]>>v.w[2];}
ostream&operator<<(ostream&out,const V&v){return out<<v.w[0]<<","<<v.w[1]<<","<<v.w[2];}
struct B{
 array<V,192>b{};vector<V>g;
 V residual(V x)const{for(int i=191;i>=0;--i)if(x.bit(i))x=x^b[i];return x;}
 bool has(V x)const{int k;while((k=x.top())>=0){if(!b[k].bit(k))return false;x=x^b[k];}return true;}
 bool add(V x){V z=x;int k;while((k=z.top())>=0){if(!b[k].bit(k)){b[k]=z;g.push_back(x);return true;}z=z^b[k];}return false;}
};
struct Gate{int row;V a,b,c;};struct Result{B end;vector<Gate>g;bool limited=false;};
Result close(B start,const B &w,const vector<Gate>&ops,int maxD){
 Result r{start};
 for(;;){
   size_t d=r.end.g.size();if(d==w.g.size())return r;
   for(const auto&g:ops)if(w.has(g.c)&&r.end.has(g.a)&&r.end.has(g.b)&&r.end.add(g.c))r.g.push_back(g);
   if(d!=r.end.g.size())continue;if(d>maxD){r.limited=true;return r;}
   vector<vector<V>>cross(d,vector<V>(d));auto src=r.end.g;
   for(size_t i=0;i<d;++i)for(size_t j=0;j<d;++j)cross[i][j]=w.residual(src[i]&src[j]);
   V a;vector<V>rs(d);bool ch=false;
   for(unsigned idx=1;idx<1u<<(d-1);++idx){
     unsigned z=1+countr_zero(idx);a=a^src[z];array<int,192>p{};array<V,32>piv{},orig{};int n=0;
     for(size_t j=0;j<d;++j){rs[j]=rs[j]^cross[z][j];V x=rs[j],b=src[j];int k;
       while((k=x.top())>=0){int h=p[k];if(!h){p[k]=++n;piv[n]=x;orig[n]=b;break;}x=x^piv[h];b=b^orig[h];}
       if(k<0&&r.end.add(a&b)){r.g.push_back({-1,a,b,a&b});ch=true;}
     }if(ch)break;
   }
   if(!ch)return r;
 }
}
struct Candidate{V v,a,b,r;unsigned complexity;};
vector<Candidate> options(const B&s,const B&w,int maxweight){
 vector<V>u{V{}};for(auto v:s.g)if(v!=s.g[0]){size_t n=u.size();for(size_t j=0;j<n;++j)u.push_back(u[j]^v);}
 map<V,Candidate>zs;
 for(size_t i=1;i<u.size();++i)if(popcount(i)<=maxweight)for(size_t j=1;j<i;++j)if(popcount(j)<=maxweight&&j<(i^j)){
     V c=u[i]&u[j],r=w.residual(c);if(r.top()<0)continue;unsigned wgt=popcount(i)+popcount(j);
     if(!zs.contains(r)||zs[r].complexity>wgt)zs[r]={c,u[i],u[j],r,wgt};
 }
 vector<Candidate>ans;for(auto [v,row]:zs)ans.push_back(row);sort(ans.begin(),ans.end(),[](auto&a,auto&b){return a.complexity<b.complexity;});return ans;
}
int main(int argc,char**argv){int max=argc>1?atoi(argv[1]):100000,dmax=argc>2?atoi(argv[2]):14;
 int nn,nt,ng;cin>>nn>>nt>>ng;B s,t;V v;for(int i=0;i<nn;++i){cin>>v;s.add(v);}for(int i=0;i<nt;++i){cin>>v;t.add(v);}vector<Gate>g(ng);for(auto&p:g)cin>>p.row>>p.a>>p.b>>p.c;
 auto b=close(s,t,g,17);cout<<"base "<<b.end.g.size()<<"/"<<t.g.size()<<endl;auto opts=options(b.end,t,argc>3?atoi(argv[3]):8);
 cout<<"external pool "<<opts.size()<<endl;size_t best=0,cap=0;int n=0,solutions=0,nsol=argc>4?atoi(argv[4]):1;
 for(auto &a:opts){if(n++>=max)break;B t1=t;t1.add(a.v);B s1=b.end;s1.add(a.v);auto r=close(s1,t1,g,dmax);best=std::max(best,r.end.g.size());cap+=r.limited;
    if(r.end.g.size()==t1.g.size()){
       cout<<"SOLUTION "<<n<<" ";for(auto q:b.g)cout<<q.a<<":"<<q.b<<" ";cout<<a.a<<":"<<a.b<<" ";for(auto q:r.g)cout<<q.a<<":"<<q.b<<" ";cout<<endl;if(++solutions>=nsol)return 0;
    }
    if(n%2000==0)cout<<"checked "<<n<<" peak "<<best<<" capped "<<cap<<endl;
 }cout<<"done "<<n<<" peak "<<best<<" capped "<<cap<<endl;
}
