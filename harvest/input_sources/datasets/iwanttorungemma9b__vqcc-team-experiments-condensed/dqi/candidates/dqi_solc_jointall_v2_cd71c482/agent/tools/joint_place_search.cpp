#include <array>
#include <vector>
#include <fstream>
#include <iostream>
#include <unordered_set>
#include <algorithm>
#include <chrono>
#include <cstdint>
using Rows = std::array<uint32_t, 24>;
constexpr uint64_t mask24 = (1ULL<<24)-1;
std::vector<uint64_t> nullspace(const Rows &l1, const Rows &s1,
                              const Rows &l2, const Rows &s2) {
    std::array<uint64_t,48> b{};
    for (int point=0;point<2;point++) for(int bit=0;bit<24;bit++) {
        auto &l = point ? l2 : l1; auto &s = point ? s2 : s1;
        uint64_t v = uint64_t(l[bit]) | (uint64_t(s[bit])<<24);
        while(v) {int p=63-__builtin_clzll(v); if(b[p]) v^=b[p]; else {b[p]=v;break;}}
    }
    std::vector<uint64_t> out;
    for(int free=0;free<48;free++) if(!b[free]) {
        uint64_t v=1ULL<<free;
        for(int p=0;p<48;p++) if(b[p] && __builtin_parityll(b[p]&v)) v|=1ULL<<p;
        out.push_back(v);
    }
    return out;
}
uint32_t row_apply(const Rows &rows, uint32_t x) {
    uint32_t out=0;
    for(int i=0;i<24;i++) out |= uint32_t(__builtin_parity(rows[i]&x))<<i;
    return out;
}
uint32_t columns_apply(const Rows &columns, uint32_t x) {
    uint32_t out=0;
    while(x) {int p=__builtin_ctz(x);x&=x-1;out^=columns[p];}
    return out;
}
int main(int argc,char **argv) {
    std::ifstream f(argv[1]); int k,nc,np;f>>k>>nc>>np;int ns=(1<<k)-1;
    std::vector<int> cs(nc); for(auto &x:cs)f>>x;
    std::vector<std::vector<Rows>> L(np,std::vector<Rows>(ns));
    for(auto &p:L)for(auto &s:p)for(auto &x:s)f>>x;
    std::vector<std::vector<Rows>> S(nc,std::vector<Rows>(np));
    for(auto &c:S)for(auto &p:c)for(auto &x:p)f>>x;
    std::vector<Rows> gauge(ns);for(auto &s:gauge)for(auto &x:s)f>>x;
    if(!f) {std::cerr<<"Bad input\n";return 1;}
    auto start=std::chrono::steady_clock::now();uint64_t tested=0,frames=0;
    std::array<uint64_t,49> histogram{};int best=0,found=0;
    std::ofstream out(argv[2]);out<<"[";
    int target=argc>3?std::stoi(argv[3]):3;
    for(int z=0;z<nc;z++) {
        int chartbest=0;bool done=false;
        for(int a=0;a<np && !done;a++)for(int b=a+1;b<np && !done;b++)for(int sb=0;sb<ns && !done;sb++) {
            auto nb=nullspace(L[a][0],S[z][a],L[b][sb],S[z][b]);
            tested++;histogram[nb.size()]++;
            if(nb.empty())continue;
            if(nb.size()>16) {std::cerr<<"Unexpected large nullspace "<<nb.size()<<"\n";return 2;}
            std::unordered_set<uint64_t> seen;
            for(uint32_t bits=1;bits<(1U<<nb.size()) && !done;bits++) {
                uint64_t v=0;for(int j=0;j<(int)nb.size();j++)if(bits>>j&1)v^=nb[j];
                if(!(v&mask24) || !(v>>24) || seen.count(v))continue;
                uint32_t lam=v&mask24,sigma=v>>24;
                for(auto &g:gauge) seen.insert(uint64_t(columns_apply(g,lam)) | (uint64_t(columns_apply(g,sigma))<<24));
                frames++;
                std::vector<std::pair<int,int>> matches;
                for(int p=0;p<np;p++) {
                    auto rhs=row_apply(S[z][p],sigma);
                    for(int s=0;s<ns;s++) if(row_apply(L[p][s],lam)==rhs) {matches.push_back({p,s+1});break;}
                }
                chartbest=std::max(chartbest,int(matches.size()));best=std::max(best,chartbest);
                if((int)matches.size()>=target) {
                    if(found++)out<<",";
                    out<<"{\"c\":"<<cs[z]<<",\"lambda\":"<<lam<<",\"sigma\":"<<sigma<<",\"places\":[";
                    for(int j=0;j<(int)matches.size();j++) {if(j)out<<",";out<<matches[j].first;}
                    out<<"],\"scales\":[";
                    for(int j=0;j<(int)matches.size();j++) {if(j)out<<",";out<<matches[j].second;}
                    out<<"]}";out.flush();
                    std::cout<<"FOUND c="<<cs[z]<<" matched="<<matches.size()<<" lambda="<<lam<<" sigma="<<sigma<<"\n"<<std::flush;
                    done=true;
                }
            }
        }
        std::cout<<"chart "<<cs[z]<<" best "<<chartbest<<" tested "<<tested<<" frames "<<frames<<"\n"<<std::flush;
    }
    out<<"]\n";
    std::cout<<"DONE best="<<best<<" found="<<found<<" tested="<<tested<<" frames="<<frames<<" seconds="
        <<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<" nullity_hist=";
    for(int i=0;i<49;i++)if(histogram[i])std::cout<<i<<":"<<histogram[i]<<" ";
    std::cout<<"\n";
}
