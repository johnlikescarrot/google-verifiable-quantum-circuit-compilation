// Complete two-bit affine feasibility with finite per-input seed alternatives.
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>

constexpr int n=255;
using U=uint64_t;
struct Eq { U mask{}; bool rhs{}; };
struct Basis {
    std::array<Eq,64> rows{};
    Eq reduce(Eq eq) const {
        for (int j=63-std::countl_zero(eq.mask); j>=0; --j) {
            if (((eq.mask>>j)&1) && rows[j].mask) {
                eq.mask ^= rows[j].mask;
                eq.rhs ^= rows[j].rhs;
            }
        }
        return eq;
    }
    bool add(Eq eq) {
        eq=reduce(eq);
        if (!eq.mask) return !eq.rhs;
        rows[63-std::countl_zero(eq.mask)] = eq;
        return true;
    }
    U solution() const {
        U value=0;
        for (int j=0;j<64;++j)
            if (rows[j].mask && (std::popcount(value & rows[j].mask)%2 != rows[j].rhs))
                value |= U{1}<<j;
        return value;
    }
};
using Clause=std::array<Eq,2>;

bool solve(Basis b, const std::vector<Clause>& clauses, U& value, int& budget) {
    if (--budget<0) return false;
    Eq first{}, second{};
    for (const auto& cl: clauses) {
        Eq a=b.reduce(cl[0]), c=b.reduce(cl[1]);
        if ((!a.mask && !a.rhs) || (!c.mask && !c.rhs)) continue;
        if (a.mask==c.mask && a.rhs!=c.rhs) continue;
        if (!a.mask || !c.mask || a.mask==c.mask) {
            Eq e=a.mask ? a:c;
            if (!e.mask || !b.add(e)) return false;
            return solve(b,clauses,value,budget);
        }
        if (!first.mask) {first=a; second=c;}
    }
    if (!first.mask) {value=b.solution(); return true;}
    Basis next=b;
    next.add(first);
    if (solve(next,clauses,value,budget)) return true;
    first.rhs=!first.rhs;
    b.add(first);
    if (!b.add(second)) return false;
    return solve(b,clauses,value,budget);
}

int main(int argc,char** argv) {
    if (argc<3) return 1;
    std::ifstream in(argv[1],std::ios::binary);
    uint32_t dim[5]{};
    in.read(reinterpret_cast<char*>(dim),sizeof(dim));
    if (dim[0]!=n || dim[3]+dim[4]>=64) return 2;
    U stable[2][n]{};
    uint16_t dynamic[2][n][32]{};
    uint32_t valid[n]{};
    for (int k=0;k<2;++k) {
        in.read(reinterpret_cast<char*>(stable[k]),sizeof(stable[k]));
        in.read(reinterpret_cast<char*>(dynamic[k]),sizeof(dynamic[k]));
    }
    in.read(reinterpret_cast<char*>(valid),sizeof(valid));
    if (!in) return 3;
    std::vector<std::array<uint32_t,n>> pre[2];
    for (int k=0;k<2;++k) {
        pre[k].resize(1U<<dim[k+1]);
        for (unsigned m=0;m<pre[k].size();++m) for(int i=0;i<n;++i)
            for (int t=0;t<32;++t)
                if (std::popcount(m&dynamic[k][i][t])%2)
                    pre[k][m][i] |= 1U<<t;
    }
    std::ofstream out(argv[2]);
    int systems=0, linear=0, hits=0, unfinished=0;
    for (unsigned a=1;a<pre[0].size();++a) for (unsigned e=1;e<pre[1].size();++e) {
        ++systems;
        Basis basis;
        std::vector<Clause> clauses;
        bool ok=true;
        for(int i=0;i<n && ok;++i) {
            const U aa=stable[0][i], bb=stable[1][i]<<dim[3];
            const uint32_t flip=i<63?UINT32_MAX:0;
            const uint32_t A=pre[0][a][i]^flip, B=pre[1][e][i]^flip, g=valid[i];
            unsigned mask=0;
            if (g & ~A & ~B) mask|=1;
            if (g & A & ~B) mask|=2;
            if (g & ~A & B) mask|=4;
            if (g & A & B) mask|=8;
            int size=std::popcount(mask);
            if (size==4) continue;
            if (size==3) {
                int no=std::countr_zero(15U^mask);
                clauses.push_back({Eq{aa,!(no&1)},Eq{bb,!(no&2)}});
                continue;
            }
            if (!size) return 4;
            int first=std::countr_zero(mask);
            if (size==1) {
                ok=basis.add({aa,bool(first&1)}) && basis.add({bb,bool(first&2)});
                continue;
            }
            const int diff=first^std::countr_zero(mask&(mask-1));
            if (diff==1) ok=basis.add({bb,bool(first&2)});
            if (diff==2) ok=basis.add({aa,bool(first&1)});
            if (diff==3) ok=basis.add({aa^bb,bool(std::popcount(unsigned(first))%2)});
        }
        if (ok) {
            ++linear;
            U solution;
            int budget=argc>3? std::stoi(argv[3]):280;
            if (solve(basis,clauses,solution,budget)) {
                ++hits;
                out<<a<<' '<<e<<' '<<(solution&((U{1}<<dim[3])-1))<<' '<<(solution>>dim[3])<<'\n';
            }
            else if (budget<0) ++unfinished;
        }
    }
    std::cout<<"systems "<<systems<<" linear-feasible "<<linear<<" exact-feasible "<<hits
             <<" budget-limited "<<unfinished<<std::endl;
}
