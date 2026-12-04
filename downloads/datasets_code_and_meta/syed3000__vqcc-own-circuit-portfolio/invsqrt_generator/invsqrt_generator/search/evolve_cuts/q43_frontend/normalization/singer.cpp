#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <set>
#include <vector>
#include <map>
using namespace std;
int app(int m,int x){int y=0;for(int j=0;j<3;++j)if(x>>j&1)y^=m>>(3*j)&7;return y;}
int mul(int a,int b){return app(a,b&7)|(app(a,b>>3&7)<<3)|(app(a,b>>6&7)<<6);}
int main(int argc,char**argv){
    int depth=argc>1?atoi(argv[1]):5,I=1|(2<<3)|(4<<6);
    vector<int>gl,ops;map<int,int>at;for(int m=1;m<512;++m){bool z=false;for(int x=1;x<8;++x)if(!app(m,x))z=true;if(!z){at[m]=gl.size();gl.push_back(m);}}
    for(int u=1;u<8;++u)for(int v=1;v<8;++v)if((popcount((unsigned)(u&v))&1)==0){int m=I;for(int j=0;j<3;++j)if(v>>j&1)m^=u<<(3*j);ops.push_back(m);}
    vector<array<int,21>>act(168);for(int g=0;g<168;++g)for(int t=0;t<21;++t)act[g][t]=at[mul(ops[t],gl[g])];
    int r=2|(4<<3)|(3<<6);vector<int>h{I};for(int j=1;j<7;++j)h.push_back(mul(r,h.back()));
    vector<array<uint64_t,3>>cos;set<array<uint64_t,3>>uniq;
    for(auto m:gl){array<uint64_t,3>c{};for(auto x:h){int y=at[mul(m,x)];c[y/64]|=1ull<<(y%64);}if(uniq.insert(c).second)cos.push_back(c);}
    vector<int>path{0};bool solved=false;uint64_t tested=0;
    auto rec=[&](auto&&self,vector<int>state)->void{
      if(solved)return;
      if(path.size()==depth){
        ++tested;array<uint64_t,3>v{};for(int s:state)v[s/64]|=1ull<<(s%64);
        for(auto cs:cos){if((v[0]&cs[0])==cs[0]&&(v[1]&cs[1])==cs[1]&&(v[2]&cs[2])==cs[2]){int m=0;for(int g=0;g<168;++g)if(cs[g/64]>>(g%64)&1){m=gl[g];break;}
            cout<<"SOLUTION "<<depth<<" "<<m;
            for(auto p:path)cout<<" "<<ops[p];cout<<endl;solved=true;return;}
        }return;
      }
      for(int j=0;j<21;++j)if(path.back()!=j){
        vector<int>v=state;for(int s:state)v.push_back(act[s][j]);
        path.push_back(j);self(self,v);path.pop_back();if(solved)break;
      }
    };
    rec(rec,{at[I],at[ops[0]]});cout<<"tested "<<tested<<" "<<solved<<endl;
}
