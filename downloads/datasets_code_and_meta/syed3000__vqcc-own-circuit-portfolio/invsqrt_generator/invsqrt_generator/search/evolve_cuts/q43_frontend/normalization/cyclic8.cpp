#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
using U=uint32_t;
struct Switch{int a,b;};
struct Reach{
    static constexpr int MAX=2048;
    array<U,MAX> perm{},inv{};
    vector<vector<U>> stamp;
    U epoch=0;int n;
    Reach(int size):n(size){for(int i=0;i<=8;++i)stamp.emplace_back(1u<<(3*i),0);}
    bool run(const vector<Switch>&seq,bool print,bool staticOut=true){
        ++epoch;const U tag=epoch<<11;unsigned m=1;
        inv[0]=0;for(unsigned i=0;i<8;++i)inv[0]|=i<<(3*i);
        for(auto &[a,b]:seq){
            int u=3*a,v=3*b;
            for(unsigned j=0;j<m;++j){U x=inv[j],d=((x>>u)^(x>>v))&7;inv[m+j]=x^(d<<u)^(d<<v);}
            m*=2;
        }
        bool onlyFull=n>=11;
        for(unsigned i=0;i<m;++i){
            U w=inv[i],rev=0;
            for(unsigned k=0;k<8;++k)rev|=k<<(3*((w>>(3*k))&7));
            perm[i]=rev;stamp[8][rev]=tag|i;
            if(!staticOut && !onlyFull){;}
        }
        bool partial=false;
        for(unsigned i=0;i<(staticOut?m:1);++i){
            U w=perm[i];bool ok=true;
            array<U,11>codes{};codes[0]=i;
            for(int k=1;k<=n-8;++k){U target=((w>>(3*k))|(w<<(24-3*k)))&0xffffff;
                U that=stamp[8][target];if((that>>11)!=epoch){ok=false;break;}codes[k]=that&2047;}
            if(!ok)continue;
            if(!partial){
                for(unsigned j=0;j<m;++j) for(unsigned L=1;L<8;++L)stamp[L][perm[j]&((1u<<(3*L))-1)]=tag|j;
                partial=true;
            }
            for(int k=n-7;k<n;++k){
                int h=k%8;U target=((w>>(3*h))|(w<<(24-3*h)))&0xffffff;
                int L=n-k;U that=stamp[L][target&((1u<<(3*L))-1)];if((that>>11)!=epoch){ok=false;break;}codes[k]=that&2047;
            }
            if(ok&&print){cout<<"SOLUTION n "<<n<<" endpoint "<<w<<" gates";for(auto s:seq)cout<<" "<<s.a<<","<<s.b;cout<<" codes";for(int k=0;k<n;++k)cout<<" "<<codes[k];cout<<endl;}
            if(ok)return true;
        }
        return false;
    }
};
int main(int argc,char**argv){
   int n=argc>1?atoi(argv[1]):10;int dep=argc>2?atoi(argv[2]):2;
   Reach reach(n);vector<Switch>but,all;for(int i=0;i<8;++i)for(int j=i+1;j<8;++j)all.push_back({i,j});
   for(int d:{1,2,4})for(int i=0;i<8;++i)if(!(i&d))but.push_back({i,i+d});
   uint64_t tested=0;
   for(int del=0;del<12;++del){
       vector<Switch>seq=but;seq.erase(seq.begin()+del);
       auto recur=[&](auto&&self,int idx,int budget)->bool{
          if(budget==0){++tested;return reach.run(seq,true);}
          for(int j=idx;j<(int)seq.size();++j){auto old=seq[j];
            for(auto s:all){if(s.a==old.a&&s.b==old.b)continue;seq[j]=s;if(self(self,j+1,budget-1))return true;}
            seq[j]=old;
          }
          return false;
       };
       for(int d=0;d<=dep;++d)if(recur(recur,0,d))return 0;
       cout<<"deletion "<<del<<" cumulative "<<tested<<endl;
   }
}
