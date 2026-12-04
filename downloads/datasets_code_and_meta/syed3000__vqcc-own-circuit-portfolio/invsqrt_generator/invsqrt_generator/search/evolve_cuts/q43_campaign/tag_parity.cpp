// Search angular and inverse affine parities under per-input allowed seed sets.
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>

constexpr int count = 255;
using Bits = std::array<uint32_t, count>;

struct Decoder {
    Bits value{};
    uint64_t mask = 0;
    void toggle(int p, const std::vector<Bits>& pins) {
        mask ^= uint64_t{1} << p;
        for (int i = 0; i < count; ++i) value[i] ^= pins[p][i];
    }
};

struct Price { int impossible, narrow, recodes; };

Price price(const Decoder (&d)[2], const Bits& good, const Bits& current) {
    Price p{};
    for (int i = 0; i < count; ++i) {
        const uint32_t label = i < 63 ? 0 : UINT32_MAX;
        const uint32_t opts = good[i] & (d[0].value[i] ^ label) & (d[1].value[i] ^ label);
        p.impossible += opts == 0;
        p.narrow += !std::has_single_bit(opts) ? 0 : 1;
        p.recodes += !(opts & current[i]);
    }
    return p;
}

double utility(Price p) { return p.impossible + 0.022*p.narrow + 0.0002*p.recodes; }

int main(int argc, char** argv) {
    if (argc < 4) return 1;
    std::ifstream in(argv[1], std::ios::binary);
    uint32_t dim[3];
    in.read(reinterpret_cast<char*>(dim), sizeof(dim));
    if (dim[0] != count) return 2;
    Bits good{}, current{};
    std::array<uint8_t, count> native{};
    in.read(reinterpret_cast<char*>(good.data()), sizeof(good));
    in.read(reinterpret_cast<char*>(native.data()), native.size());
    for (int i = 0; i < count; ++i) current[i] = 1U << native[i];
    std::vector<Bits> pins[2];
    for (int k = 0; k < 2; ++k) {
        pins[k].resize(dim[k+1]);
        in.read(reinterpret_cast<char*>(pins[k].data()), pins[k].size()*sizeof(Bits));
    }
    if (!in) return 3;
    std::mt19937_64 rng(std::stoull(argv[2]));
    const int rounds = std::stoi(argv[3]);
    std::uniform_real_distribution<double> unit(0,1);
    int best = count+1;
    for (int r = 0; r < rounds; ++r) {
        Decoder d[2];
        for (int k = 0; k < 2; ++k)
            for (int j = 0; j < static_cast<int>(pins[k].size()); ++j)
                if (rng() & 1) d[k].toggle(j, pins[k]);
        double val = utility(price(d, good, current));
        for (int it = 0; it < 2200; ++it) {
            const int side = rng()%2;
            const int changes = 1+(rng()%10 < 4)+(rng()%10 < 2);
            std::array<int,3> move{};
            for (int j = 0; j < changes; ++j) {
                move[j] = rng()%pins[side].size();
                d[side].toggle(move[j], pins[side]);
            }
            const Price detail = price(d, good, current);
            if (detail.impossible < best) {
                best = detail.impossible;
                std::cout << r << ' ' << it << ' ' << best << ' ' << detail.narrow << ' '
                          << detail.recodes << ' ' << d[0].mask << ' ' << d[1].mask << std::endl;
                if (!best) return 0;
            }
            const double next = utility(detail);
            const double temp = 1.65*(1.0-static_cast<double>(it)/2200)+0.09;
            if (next <= val || unit(rng) < std::exp((val-next)/temp))
                val = next;
            else
                for (int j = 0; j < changes; ++j) d[side].toggle(move[j], pins[side]);
        }
    }
}
