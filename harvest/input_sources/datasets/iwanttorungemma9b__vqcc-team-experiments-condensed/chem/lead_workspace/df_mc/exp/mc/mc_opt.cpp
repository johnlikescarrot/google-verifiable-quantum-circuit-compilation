// df-mc: MC optimisation of a loader XAG with mockturtle (cut rewriting with the built-in 6-input MC-optimal database).
#include <mockturtle/networks/xag.hpp>
#include <sstream>
#include <map>
#include <mockturtle/algorithms/cut_rewriting.hpp>
#include <mockturtle/algorithms/node_resynthesis/xag_minmc2.hpp>
#include <mockturtle/algorithms/cleanup.hpp>
#include <mockturtle/algorithms/simulation.hpp>
#include <mockturtle/algorithms/xag_optimization.hpp>
#include <mockturtle/algorithms/xag_resub_withDC.hpp>
#include <mockturtle/views/fanout_view.hpp>
#include <mockturtle/views/depth_view.hpp>
#include <mockturtle/properties/mccost.hpp>
#include <mockturtle/utils/cost_functions.hpp>
#include <kitty/dynamic_truth_table.hpp>
#include <kitty/operations.hpp>
#include <fstream>
#include <iostream>
#include <vector>
#include <cstdlib>
using namespace mockturtle;
static std::vector<std::vector<uint8_t>> load_tt(const char* fn) {
  // raw npy: header then 2048*40 uint8
  std::ifstream f(fn, std::ios::binary); std::vector<char> buf((std::istreambuf_iterator<char>(f)), {});
  uint16_t hl = *(uint16_t*)&buf[8]; size_t off = 10 + hl;
  std::vector<std::vector<uint8_t>> tt(40, std::vector<uint8_t>(2048));
  for (int a = 0; a < 2048; a++) for (int j = 0; j < 40; j++) tt[j][a] = buf[off + a * 40 + j];
  return tt;
}
static bool check(xag_network const& x, std::vector<std::vector<uint8_t>> const& tt) {
  default_simulator<kitty::dynamic_truth_table> sim(11);
  auto res = simulate<kitty::dynamic_truth_table>(x, sim);
  for (int j = 0; j < (int)x.num_pos(); j++) for (int a = 0; a < 1220; a++)
    if ((int)kitty::get_bit(res[j], a) != (int)tt[j][a]) { std::cerr << "mismatch o" << j << " a" << a << "\n"; return false; }
  return true;
}
int main(int argc, char** argv) {
  xag_network xag;
  { // simple BENCH subset reader: INPUT/OUTPUT/AND/XOR/NOT/BUFF
    std::ifstream f(argv[1]); std::string line; std::map<std::string, xag_network::signal> sig; std::vector<std::string> outs;
    while (std::getline(f, line)) {
      if (line.rfind("INPUT(", 0) == 0) { auto n = line.substr(6, line.size() - 7); sig[n] = xag.create_pi(); continue; }
      if (line.rfind("OUTPUT(", 0) == 0) { outs.push_back(line.substr(7, line.size() - 8)); continue; }
      auto eq = line.find(" = "); if (eq == std::string::npos) continue;
      auto lhs = line.substr(0, eq); auto rhs = line.substr(eq + 3); auto lp = rhs.find('('); auto op = rhs.substr(0, lp);
      auto args = rhs.substr(lp + 1, rhs.size() - lp - 2); std::vector<std::string> av; std::stringstream ss(args); std::string tok;
      while (std::getline(ss, tok, ',')) { while (!tok.empty() && tok[0] == ' ') tok.erase(0, 1); av.push_back(tok); }
      if (op == "AND") sig[lhs] = xag.create_and(sig.at(av[0]), sig.at(av[1]));
      else if (op == "XOR") sig[lhs] = xag.create_xor(sig.at(av[0]), sig.at(av[1]));
      else if (op == "NOT") sig[lhs] = xag.create_not(sig.at(av[0]));
      else if (op == "BUFF") sig[lhs] = sig.at(av[0]);
      else { std::cerr << "bad op " << op << "\n"; return 1; }
    }
    for (auto& o : outs) xag.create_po(sig.at(o));
  }
  auto tt = load_tt(argv[2]);
  xag = cleanup_dangling(xag);
  std::cout << "read: gates " << xag.num_gates() << " MC " << *multiplicative_complexity(xag) << " ok " << check(xag, tt) << std::endl;
  future::xag_minmc_resynthesis resyn;
  for (int it = 0; it < 4; it++) {
    cut_rewriting_params ps; ps.cut_enumeration_ps.cut_size = (getenv("CUT") ? atoi(getenv("CUT")) : 6); ps.cut_enumeration_ps.cut_limit = 12;
    xag = cut_rewriting<xag_network, decltype(resyn), mc_cost<xag_network>>(xag, resyn, ps, nullptr);
    xag = cleanup_dangling(xag);
    std::cout << "cut_rewriting it" << it << ": gates " << xag.num_gates() << " MC " << *multiplicative_complexity(xag) << " ok " << check(xag, tt) << std::endl;
  }
  for (int it = 0; it < 2; it++) {
    resubstitution_params rps; rps.max_inserts = 2; rps.max_pis = 12; rps.max_divisors = 1000; rps.use_dont_cares = true;
    using view_t = depth_view<fanout_view<xag_network>>; fanout_view<xag_network> fv{ xag }; view_t rv{ fv };
    resubstitution_minmc_withDC(rv, rps);
    xag = cleanup_dangling(xag);
    std::cout << "resub_minmc it" << it << ": gates " << xag.num_gates() << " MC " << *multiplicative_complexity(xag) << " ok " << check(xag, tt) << std::endl;
  }
  xag = xag_constant_fanin_optimization(xag);
  xag = cleanup_dangling(xag);
  std::cout << "const_fanin: gates " << xag.num_gates() << " MC " << *multiplicative_complexity(xag) << " ok " << check(xag, tt) << std::endl;
  return 0;
}
