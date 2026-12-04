// Search 3-AND circuits of the form C*(U*V+M) + W*Z + L on the measured care chart.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <unordered_map>
#include <vector>
using namespace std;
using Word=uint64_t;
struct Bits{
    array<Word,3> a{};
    Bits operator^(const Bits& b)const{return {{a[0]^b.a[0],a[1]^b.a[1],a[2]^b.a[2]}};}
    Bits operator&(const Bits& b)const{return {{a[0]&b.a[0],a[1]&b.a[1],a[2]&b.a[2]}};}
    bool operator==(const Bits& b)const{return a==b.a;}
    int pivot()const{for(int i=2;i>=0;i--)if(a[i])return 64*i+63-__builtin_clzll(a[i]);return -1;}
    bool at(int i)const{return(a[i/64]>>(i%64))&1;}
};
struct Space{
    array<Bits,192> b{};vector<int> piv;
    Bits norm(Bits v)const{for(int z:piv)if(v.at(z))v=v^b[z];return v;}
    void add(Bits v){v=norm(v);int z=v.pivot();if(z>=0){b[z]=v;piv.push_back(z);sort(piv.begin(),piv.end(),greater<int>());}}
};
Word fold(Bits v){return v.a[0]^(v.a[1]<<19)^(v.a[1]>>45)^(v.a[2]<<33)^(v.a[2]>>31);}
struct Form{int code,x,y,z,t;};
int main(int argc,char**argv){
    if(argc<2)return 2;
    ifstream f(argv[1]);int n,wmax,cmax;f>>n;wmax=argc>2?atoi(argv[2]):3;cmax=argc>3?atoi(argv[3]):3;
    Bits one{},goal{};vector<Bits> base(n);auto read=[&](Bits&v){f>>hex>>v.a[0]>>v.a[1]>>v.a[2]>>dec;};read(one);read(goal);for(auto&v:base)read(v);
    vector<Bits> forms(1<<n);
    for(int i=1;i<(1<<n);i++){int h=__builtin_ctz(i);forms[i]=base[h]^forms[i&(i-1)];}
    vector<Form> cand,outs;
    for(int code=1;code<(1<<n);code++){
        int d=__builtin_popcount((unsigned)code);if(d<=max(wmax,cmax)){int w=code;array<int,4> z{n,n,n,n};for(int j=0;j<min(4,d);j++){z[j]=__builtin_ctz(w);w&=w-1;}Form s{code,z[0],z[1],z[2],z[3]};if(d<=wmax)cand.push_back(s);if(d<=cmax)outs.push_back(s);}
    }
    auto cmp=[](Form a,Form b){return __builtin_popcount((unsigned)a.code)<__builtin_popcount((unsigned)b.code);};stable_sort(cand.begin(),cand.end(),cmp);stable_sort(outs.begin(),outs.end(),cmp);
    vector<array<Word,16>> pro(cand.size()),cub(cand.size());if(n>=16)return 2;
    unordered_map<Word,uint32_t> index;index.reserve(cand.size()*cand.size()/3+1);long long count=0;
    for(auto oc:outs){
        ++count;const auto C=forms[oc.code];Space b;b.add(one);for(auto w:base){b.add(w);b.add(C&w);}
        Word Y=fold(b.norm(goal));
        for(int i=0;i<cand.size();i++){auto u=forms[cand[i].code];pro[i].fill(0);cub[i].fill(0);
            for(int j=0;j<n;j++){pro[i][j]=fold(b.norm(u&base[j]));cub[i][j]=fold(b.norm(u&base[j]&C));}}
        index.clear();index.emplace(0,0xFFFFFFFF);
        for(int i=0;i<cand.size();i++)for(int j=0;j<i;j++){auto v=cand[j];auto &p=pro[i];index.emplace(p[v.x]^p[v.y]^p[v.z]^p[v.t],(i<<16)|j);}
        for(int i=0;i<cand.size();i++)for(int j=0;j<i;j++){auto v=cand[j];auto &p=pro[i],&r=cub[i];
            const Word Q=p[v.x]^p[v.y]^p[v.z]^p[v.t],R=r[v.x]^r[v.y]^r[v.z]^r[v.t];auto H=forms[cand[i].code]&forms[v.code];
            for(int sign=0;sign<2;sign++){
                auto it=index.find(Y^R^(sign?Q:0));if(it==index.end())continue;
                uint32_t ij=it->second;int wi=ij==0xFFFFFFFF?0:cand[ij>>16].code,wj=ij==0xFFFFFFFF?0:cand[ij&65535].code;
                auto yy=goal^(C&H)^(sign?H:Bits{})^(forms[wi]&forms[wj]);
                if(b.norm(yy).pivot()<0){cout<<oc.code<<" "<<cand[i].code<<" "<<v.code<<" "<<wi<<" "<<wj<<" "<<sign<<" "<<count<<endl;return 0;}
            }
        }
    }
    cout<<"none among "<<count<<" outer and "<<cand.size()<<" per inner factor"<<endl;
}
