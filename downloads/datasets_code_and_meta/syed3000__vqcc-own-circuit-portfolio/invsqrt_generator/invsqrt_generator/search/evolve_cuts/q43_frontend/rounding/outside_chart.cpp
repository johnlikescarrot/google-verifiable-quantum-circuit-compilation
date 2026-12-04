#define main oldmain
#include "close_chart.cpp"
#undef main
#include <map>
#include <algorithm>
#include <unordered_set>
struct Map {
  std::array<std::array<V,256>,8> table{};
  explicit Map(const Chart &s){
    for(int i=0;i<8;++i){
      for(int j=0;j<8;++j)table[i][1<<j]=s.residual(V{1}<<(i*8+j));
      for(int j=1;j<256;++j)if(j&(j-1))table[i][j]=table[i][j&(j-1)]^table[i][j&-j];
    }
  }
  V operator()(V x)const{
     V z=0;for(int i=0;i<8;++i){z^=table[i][x&255];x>>=8;}return z;
  }
};
Chart addtwo(const Chart &base, const std::vector<Op>&op,V m,V n){
   Chart w=base;V a=0,b=0;
   for(int i=0;i<26;++i){
       int x=(m>>i&1)+2*(n>>i&1);
       if(!x)w.add(op[i].out);
       else if(x==1 && !a)a=op[i].out;
       else if(x==2 && !b)b=op[i].out;
   }
   // The two masks can also use codes (1,3) or (2,3) exclusively.
   std::array<V,4>rep{};
   for(int i=0;i<26;++i){
     int x=(m>>i&1)+2*(n>>i&1);if(!x)continue;
     if(rep[x])w.add(rep[x]^op[i].out);else rep[x]=op[i].out;
   }
   if(rep[1]&&rep[2]&&rep[3])w.add(rep[1]^rep[2]^rep[3]);
   return w;
}
struct Result {Chart end;std::vector<Found> found;bool limited=false;};
Result close(const Chart &initial,const Chart &w,const std::vector<Op>&ops,unsigned maxD){
   Result result;result.end=initial;auto &s=result.end;Map mod(w);
   for(;;){
     size_t d=s.generators.size();
     if(d==w.generators.size())return result;
     for(auto &o:ops){V t;if(!mod(o.out) && s.reduce(o.a,t)&&s.reduce(o.b,t)&&s.add(o.out))result.found.push_back({o.a,o.b,o.out,o.row});}
     if(s.generators.size()>d)continue;
     if(d>maxD){result.limited=true;return result;}
     auto src=s.generators;
     // For each multiplicand, its W-residual products with all current directions define a linear map.
     std::vector<std::vector<V>> cross(d,std::vector<V>(d));
     for(size_t i=0;i<d;++i)for(size_t j=0;j<d;++j)cross[i][j]=mod(src[i]&src[j]);
     bool changed=false;V a=0;std::vector<V>rs(d);
     for(V idx=1,lim=V{1}<<(d-1);idx<lim;++idx){
        unsigned p=1+std::countr_zero(idx);a^=src[p];
        std::array<V,64> pv{},pt{};
        for(size_t j=0;j<d;++j){rs[j]^=cross[p][j];V u=rs[j],t=src[j];
          while(u){int bit=63-std::countl_zero(u);if(!pv[bit]){pv[bit]=u;pt[bit]=t;break;}u^=pv[bit];t^=pt[bit];}
          if(!u&&s.add(a&t)){result.found.push_back({a,t,a&t,-1});changed=true;}
        }
        if(changed)break;
     }
     if(!changed)return result;
   }
}
int main(int argc,char**argv){
  unsigned limit=argc>1?std::atoi(argv[1]):35; unsigned maxD=argc>2?std::atoi(argv[2]):16; unsigned candidates=argc>3?std::atoi(argv[3]):120;
  Chart start,full;start.add(~V{0});
  for(int j=0;j<6;++j){V p=0;for(int i=0;i<64;++i)p|=V((i>>j)&1)<<i;start.add(p);}
  full=start;std::vector<Op>ops(26);for(auto &o:ops){std::cin>>o.row>>o.a>>o.b>>o.out;full.add(o.out);}
  Map mf(full);
  V c;std::vector<V>masks;while(std::cin>>c)masks.push_back(c);
  struct Model {int score;unsigned u;V m,n;Chart w;Result base;};std::vector<Model>cases;
  for(size_t j=0;j<masks.size();++j)for(size_t k=0;k<j;++k){
      V m=masks[k],n=masks[j];if((m^n)<std::max(m,n))continue;
      auto w=addtwo(start,ops,m,n);if(w.generators.size()!=31)std::abort();
      auto near=close(start,w,ops,12);cases.push_back({(int)near.end.generators.size(),(unsigned)std::popcount(m|n),m,n,w,near});
  }
  std::sort(cases.begin(),cases.end(),[](const Model&a,const Model&b){return a.score!=b.score?a.score>b.score:a.u<b.u;});
  std::cout<<"codimension-two subspaces "<<cases.size()<<std::endl;
  size_t checked=0,limited=0,best=0;
  for(size_t ii=0;ii<cases.size()&&ii<limit;++ii){
     auto &q=cases[ii];auto &ss=q.base.end;std::vector<V>basis=ss.generators;Map bk(q.w);
     std::vector<V>terms(basis);
     // Consider cross-products of known native operands and their sparse affine conjugates in the current chart.
     for(auto &o:ops)for(V t:{o.a,o.b}){V j;if(ss.reduce(t,j))terms.push_back(t);}
     size_t nm=terms.size();for(size_t j=0;j<nm;++j)for(size_t k=0;k<j;++k)terms.push_back(terms[j]^terms[k]);
     std::sort(terms.begin(),terms.end());terms.erase(std::unique(terms.begin(),terms.end()),terms.end());
     std::map<V,std::pair<V,V>> zs;
     for(size_t j=0;j<terms.size();++j)for(size_t k=0;k<j;++k){
        V z=terms[j]&terms[k];if(mf(z))zs.try_emplace(bk(z),terms[j],terms[k]);
     }
     std::vector<std::tuple<unsigned,V,V,V>>ranked;
     for(auto &[r,ab]:zs){
       auto [a,b]=ab; V z=a&b;unsigned distance=std::min(std::popcount(r),64-std::popcount(r));
       ranked.emplace_back(distance,r,a,b);
     }
     std::sort(ranked.begin(),ranked.end());
     size_t cnt=0;
     for(auto [distance,r,a,b]:ranked){if(cnt++>=candidates)break;auto w=q.w;w.add(a&b);Chart seed=ss;seed.add(a&b);auto rr=close(seed,w,ops,maxD);
       ++checked;limited+=rr.limited;best=std::max(best,rr.end.generators.size());
       if(rr.end.generators.size()==32){std::cout<<"SOLUTION "<<q.m<<","<<q.n<<","<<a<<","<<b;for(auto &v:q.base.found)std::cout<<" "<<v.a<<","<<v.b<<","<<v.c<<","<<v.old;std::cout<<" "<<a<<","<<b<<","<<(a&b)<<",-1";for(auto &v:rr.found)std::cout<<" "<<v.a<<","<<v.b<<","<<v.c<<","<<v.old;std::cout<<std::endl;return 0;}
     }
     std::cout<<"case "<<ii<<" base "<<q.score<<" tested "<<checked<<" peak "<<best<<" limited "<<limited<<std::endl;
  }
}
