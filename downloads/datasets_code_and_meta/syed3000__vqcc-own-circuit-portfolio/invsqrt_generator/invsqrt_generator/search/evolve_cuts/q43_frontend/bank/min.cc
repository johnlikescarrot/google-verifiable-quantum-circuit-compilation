#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string>
#include <algorithm>
using U=uint64_t;
struct Basis {
    std::array<U,64> p{};
    void add(U v){while(v){int j=63-__builtin_clzll(v);if(!p[j]){p[j]=v;return;}v^=p[j];}}
    U rem(U v)const {for(int j=63;j>=0;--j)if(v>>j&1)v^=p[j];return v;}
};
struct Gate {int a,b;};
std::vector<Gate> planes(int n) {
    std::vector<Gate> out;
    for(int a=1;a<(1<<n);a++)for(int b=a+1;b<(1<<n);b++)
       if(a<b && b<(a^b))out.push_back({a,b});
    return out;
}
std::vector<U> span(const std::vector<U>& w) {
    std::vector<U> a(1ull<<w.size());for(size_t j=1;j<a.size();j++)a[j]=a[j&(j-1)]^w[__builtin_ctz(j)];return a;
}
Basis quadratic(const std::vector<U>& w) {
    Basis k;k.add(~U{0});
    for(auto a:w)for(auto b:w)k.add(a&b);
    return k;
}
bool search(const std::vector<U>& w,U f,int depth,std::vector<Gate>& out){
    const Basis k=quadratic(w);U want=k.rem(f);if(!want)return true;if(depth<=0)return false;
    auto s=span(w);
    std::array<U,256> byte[8];for(int i=0;i<8;i++){for(int j=0;j<256;j++)byte[i][j]=k.rem(U(j)<<(8*i));}
    auto rem=[&](U x){U r=0;for(int j=0;j<8;j++)r^=byte[j][(x>>(8*j))&255];return r;};
    static std::array<std::vector<Gate>,12> gl;
    auto& gs=gl[w.size()];if(gs.empty())gs=planes(w.size());
    for(auto g:gs){
        U p=s[g.a]&s[g.b];
        Basis r;
        for(U x:w)r.add(rem(p&x));
        if(r.rem(want)==0){out.push_back(g);return true;}
    }
    if(depth==1)return false;
    auto ww=w;ww.push_back(0);
    for(auto g:gs){
        ww.back()=s[g.a]&s[g.b];out.push_back(g);
        if(search(ww,f,depth-1,out))return true;
        out.pop_back();
    }
    return false;
}
int main(int argc,char**argv){
    std::vector<U>w;for(int j=0;j<6;j++){U u=0;for(int q=0;q<64;q++)u|=U(1&(q>>j))<<q;w.push_back(u);}
    U f=strtoull(argv[1],0,16);int d=atoi(argv[2]);for(int j=3;j<argc;j++)w.push_back(strtoull(argv[j],0,16));
    std::vector<Gate> out;bool ok=search(w,f,d,out);
    printf("%d",ok);for(auto g:out)printf(" %d %d",g.a,g.b);puts("");
}
