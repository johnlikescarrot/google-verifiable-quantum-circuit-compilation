#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using V=uint64_t;
struct Chart {
    std::array<V,64> piv{}, tag{};
    std::vector<V> generators;
    bool reduce(V value,V &expression) const {
        expression=0;
        while(value){
            int i=63-std::countl_zero(value);
            if(!piv[i]) return false;
            value^=piv[i]; expression^=tag[i];
        }
        return true;
    }
    V residual(V value) const {
        for (int i=63; i>=0 && value; --i)
            if((value>>i)&1) value^=piv[i];
        return value;
    }
    bool add(V value){
        V expr=V{1}<<generators.size(), x=value;
        while(x){
            int i=63-std::countl_zero(x);
            if(!piv[i]) {piv[i]=x;tag[i]=expr;generators.push_back(value);return true;}
            x^=piv[i];expr^=tag[i];
        }
        return false;
    }
};
struct Op{int row;V a,b,out;};
struct Found{V a,b,c;int old;};
int main(int argc,char**argv){
    unsigned maxD=argc>1?std::atoi(argv[1]):20;
    std::vector<Op> ops;
    for(unsigned i=0;i<26;++i){Op o;std::cin>>o.row>>o.a>>o.b>>o.out;ops.push_back(o);}
    V mask;
    while(std::cin>>mask){
        Chart start,want;start.add(~V{0});
        for(int j=0;j<6;j++){V p=0;for(int i=0;i<64;++i)p|=V((i>>j)&1)<<i;start.add(p);}
        want=start;int first=-1;
        for(int i=0;i<26;++i){if(!((mask>>i)&1))want.add(ops[i].out);else if(first<0)first=i;else want.add(ops[first].out^ops[i].out);}
        Chart now=start;std::vector<Found> found;
        std::vector<size_t> rounds;
        while(now.generators.size()<want.generators.size()){
            size_t d=now.generators.size();
            // Retain any original low-arity gate already available in this layer.
            for(const Op &o:ops){
                V t=0;
                if(want.reduce(o.out,t)&&now.reduce(o.a,t)&&now.reduce(o.b,t)&&now.add(o.out))found.push_back({o.a,o.b,o.out,o.row});
            }
            if(now.generators.size()>d){rounds.push_back(now.generators.size());continue;}
            if(d>maxD)break;
            auto src=now.generators;
            V a=0;unsigned n=d-1; V count=V{1}<<n;
            bool foundNew=false;
            for(V idx=1;idx<count;++idx){
                a^=src[1+std::countr_zero(idx)];
                std::array<V,64> basis{},factors{};
                for(auto p:src){
                    V x=want.residual(a&p),b=p;
                    while(x){
                        int j=63-std::countl_zero(x);
                        if(!basis[j]){basis[j]=x;factors[j]=b;break;}
                        x^=basis[j];b^=factors[j];
                    }
                    if(!x && now.add(a&b)){found.push_back({a,b,a&b,-1});foundNew=true;}
                }
                if(foundNew||now.generators.size()==want.generators.size())break;
            }
            if(!foundNew)break;
            rounds.push_back(now.generators.size());
        }
        std::cout<<mask<<" "<<now.generators.size()<<" "<<want.generators.size()<<" "<<found.size()<<" ";
        for(size_t d:rounds)std::cout<<d<<",";
        std::cout<<std::endl;
        if(now.generators.size()==want.generators.size()){
            std::cout<<"SOLUTION "<<mask;
            for(auto z:found)std::cout<<" "<<z.a<<","<<z.b<<","<<z.c<<","<<z.old;
            std::cout<<std::endl;
        }
    }
}
