// Bounded decimal-digit reconstruction experiment (audit-fixed version).
//
// Changes relative to the PR #25 artifact:
//   * Blind harness: N is supplied on the command line or stdin; the true
//     factors are never passed to the search.
//   * Distinct exit codes: 0 found, 1 not found, 2 node-limit abort,
//     3 input/usage error.
//   * All candidate arithmetic is overflow-checked; the exact-product test
//     uses division instead of a potentially wrapping multiplication.
//   * dq is solved directly from the digit congruence (linear congruence
//     mod 10) instead of scanning all 100 (dp, dq) pairs.  This reduces
//     candidate checks per node from 100 pairs to at most 10 dp values
//     (each with the exact set of dq solutions).  It does NOT reduce the
//     branching factor: for units digits coprime to 10 each dp still
//     yields exactly one dq, so the search tree still grows by roughly
//     a factor of 10 per digit until magnitude pruning engages.
//
// Scope limits (unchanged in principle):
//   * Both factors must have a nonzero units digit; a factor pair in which
//     a factor is a multiple of 10 is not directly represented.
//   * Digit positions 0..37 are searched, so factors >= 10^38 are not
//     constructed; the full 39-digit unsigned __int128 range is not covered.
//   * A returned pair is only checked to multiply to N; primality of the
//     factors is not tested and not guaranteed.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <string>
#include <vector>

using u128 = unsigned __int128;

namespace {

constexpr u128 kU128Max = ~static_cast<u128>(0);
constexpr uint64_t kDefaultNodeLimit = 2000000;

std::string to_string_u128(u128 v) {
    if (v == 0) return "0";
    std::string s;
    while (v > 0) {
        s.push_back(static_cast<char>('0' + static_cast<int>(v % 10)));
        v /= 10;
    }
    std::reverse(s.begin(), s.end());
    return s;
}

// Overflow-checked decimal parser.  Rejects empty strings, signs, embedded
// non-digits, and values above 2^128 - 1.
bool parse_u128(const std::string& text, u128& out) {
    if (text.empty()) return false;
    u128 v = 0;
    for (char c : text) {
        if (c < '0' || c > '9') return false;
        uint64_t d = static_cast<uint64_t>(c - '0');
        if (v > (kU128Max - d) / 10) return false;
        v = v * 10 + d;
    }
    out = v;
    return true;
}

bool parse_u64(const std::string& text, uint64_t& out) {
    if (text.empty()) return false;
    uint64_t v = 0;
    for (char c : text) {
        if (c < '0' || c > '9') return false;
        uint64_t d = static_cast<uint64_t>(c - '0');
        if (v > (std::numeric_limits<uint64_t>::max() - d) / 10) return false;
        v = v * 10 + d;
    }
    out = v;
    return true;
}

std::string trim(const std::string& s) {
    size_t b = s.find_first_not_of(" \t\r\n");
    if (b == std::string::npos) return "";
    size_t e = s.find_last_not_of(" \t\r\n");
    return s.substr(b, e - b + 1);
}

// floor(sqrt(n)) for u128.  The long-double seed is only an approximation;
// the correction loops use division so no intermediate can overflow.
u128 isqrt_u128(u128 n) {
    if (n == 0) return 0;
    u128 x = static_cast<u128>(std::sqrt(static_cast<long double>(n)));
    if (x == 0) x = 1;
    while ((x + 1) <= n / (x + 1)) ++x;
    while (x > n / x) --x;
    return x;
}

// All solutions dq in [0, 9] of  a * dq == rhs (mod 10), in ascending order.
// Fixed-size result: no allocation in the search hot loop.
struct Mod10Solutions {
    uint64_t values[10];
    size_t count = 0;
};

Mod10Solutions solve_linear_mod10(int64_t a, int64_t rhs) {
    int64_t aa = ((a % 10) + 10) % 10;
    int64_t rr = ((rhs % 10) + 10) % 10;
    int64_t g = std::gcd(aa, int64_t{10});
    Mod10Solutions sols;
    if (rr % g != 0) return sols;
    int64_t a_red = aa / g;
    int64_t m_red = 10 / g;
    int64_t r_red = rr / g;
    int64_t inv = 0;
    for (int64_t t = 0; t < m_red; ++t) {
        if ((a_red * t) % m_red == 1 % m_red) { inv = t; break; }
    }
    int64_t x0 = (inv * r_red) % m_red;
    for (int64_t x = x0; x < 10; x += m_red) {
        sols.values[sols.count++] = static_cast<uint64_t>(x);
    }
    return sols;
}

// base + digit * place, with overflow detection.  Returns false on overflow.
bool checked_add_digit(u128 base, uint64_t digit, u128 place, u128& out) {
    if (digit != 0 && place > kU128Max / digit) return false;
    u128 term = static_cast<u128>(digit) * place;
    if (base > kU128Max - term) return false;
    out = base + term;
    return true;
}

struct ReconStats {
    uint64_t visited_nodes = 0;
    uint64_t pruned_by_scale = 0;
    uint64_t pruned_by_overshoot = 0;
    uint64_t pruned_by_overflow = 0;
    bool found = false;
    bool aborted = false;
    u128 p = 0;
    u128 q = 0;
};

class AAReconstructor128 {
public:
    AAReconstructor128(u128 target_N, uint64_t node_limit)
        : N_(target_N), node_limit_(node_limit) {
        u128 tmp = N_;
        if (tmp == 0) digits_.push_back(0);
        while (tmp > 0) {
            digits_.push_back(static_cast<uint8_t>(tmp % 10));
            tmp /= 10;
        }
        limit_p_ = isqrt_u128(N_);
        max_len_ = digits_.size();
        pow10_.push_back(1);
        for (size_t i = 1; i <= 38; ++i) {
            pow10_.push_back(pow10_.back() * 10);  // 10^38 < 2^128 - 1
        }
    }

    ReconStats run() {
        stats_ = {};
        if (N_ < 2) return stats_;  // no factor pair with both factors > 1
        dfs(0, 0, 0);
        return stats_;
    }

private:
    u128 N_;
    uint64_t node_limit_;
    std::vector<uint8_t> digits_;
    std::vector<u128> pow10_;
    u128 limit_p_ = 0;
    size_t max_len_ = 0;
    ReconStats stats_;

    void dfs(size_t k, u128 p_lo, u128 q_lo) {
        if (stats_.found || stats_.aborted) return;
        ++stats_.visited_nodes;
        if (stats_.visited_nodes > node_limit_) {
            stats_.aborted = true;
            return;
        }
        if (p_lo > limit_p_) {
            ++stats_.pruned_by_scale;
            return;
        }
        if (k >= max_len_ || k >= 38) return;

        // Invariant from the parent overshoot check: p_lo * q_lo <= N_.
        // Re-check with division before multiplying, so the product below
        // is provably within u128 range.
        if (q_lo != 0 && p_lo > N_ / q_lo) {
            ++stats_.pruned_by_overshoot;
            return;
        }
        u128 p10 = pow10_[k];
        u128 base_prod = p_lo * q_lo;
        uint64_t existing_col =
            static_cast<uint64_t>((base_prod / p10) % 10);
        int64_t target_d = digits_[k];
        uint64_t p0 = static_cast<uint64_t>(p_lo % 10);
        uint64_t q0 = static_cast<uint64_t>(q_lo % 10);

        uint64_t start_d = (k == 0) ? 1 : 0;
        for (uint64_t dp = start_d; dp <= 9; ++dp) {
            u128 next_p = 0;
            if (!checked_add_digit(p_lo, dp, p10, next_p)) {
                ++stats_.pruned_by_overflow;
                continue;
            }
            if (next_p > limit_p_) {
                ++stats_.pruned_by_scale;
                continue;
            }

            // Solve the digit congruence for dq directly:
            //   k == 0:  dp * dq                  == target (mod 10)
            //   k >= 1:  existing + dp*q0 + dq*p0 == target (mod 10)
            Mod10Solutions dq_sols;
            if (k == 0) {
                dq_sols = solve_linear_mod10(static_cast<int64_t>(dp), target_d);
            } else {
                int64_t rhs = target_d - static_cast<int64_t>(existing_col) -
                              static_cast<int64_t>(dp * q0);
                dq_sols = solve_linear_mod10(static_cast<int64_t>(p0), rhs);
            }

            for (size_t si = 0; si < dq_sols.count; ++si) {
                uint64_t dq = dq_sols.values[si];
                if (k == 0 && dq == 0) continue;  // nonzero units digit
                u128 next_q = 0;
                if (!checked_add_digit(q_lo, dq, p10, next_q)) {
                    ++stats_.pruned_by_overflow;
                    continue;
                }
                if (next_p > 0 && next_q > N_ / next_p) {
                    ++stats_.pruned_by_overshoot;
                    continue;
                }
                // Exact-product test via division: no wrapping multiply.
                if (next_p > 1 && next_q > 1 && N_ % next_p == 0 &&
                    N_ / next_p == next_q) {
                    stats_.found = true;
                    stats_.p = std::min(next_p, next_q);
                    stats_.q = std::max(next_p, next_q);
                    return;
                }
                dfs(k + 1, next_p, next_q);
                if (stats_.found || stats_.aborted) return;
            }
        }
    }
};

int exit_code_for(const ReconStats& st) {
    if (st.found) return 0;
    if (st.aborted) return 2;
    return 1;
}

void print_result(u128 N, const ReconStats& st, double ms) {
    std::cout << "result="
              << (st.found ? "RECONSTRUCTED"
                           : (st.aborted ? "ABORTED_NODE_LIMIT" : "NOT_FOUND"))
              << " N=" << to_string_u128(N);
    if (st.found) {
        std::cout << " p=" << to_string_u128(st.p)
                  << " q=" << to_string_u128(st.q);
    }
    std::cout << " nodes=" << st.visited_nodes
              << " pruned_scale=" << st.pruned_by_scale
              << " pruned_overshoot=" << st.pruned_by_overshoot
              << " pruned_overflow=" << st.pruned_by_overflow
              << " elapsed_ms=" << ms << "\n";
}

int run_one(u128 N, uint64_t node_limit) {
    auto t0 = std::chrono::steady_clock::now();
    AAReconstructor128 recon(N, node_limit);
    ReconStats st = recon.run();
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    print_result(N, st, ms);
    return exit_code_for(st);
}

int run_fixtures() {
    // The four original 13-digit fixtures.  Known factors are used only to
    // construct N and to verify the output; the search receives only N.
    struct Fixture { const char* label; uint64_t p; uint64_t q; };
    const Fixture fixtures[] = {
        {"Balanced", 1000003ULL, 1000033ULL},
        {"UnbalancedA", 10007ULL, 100000007ULL},
        {"UnbalancedB", 1009ULL, 1000000007ULL},
        {"UnbalancedC", 101ULL, 10000000019ULL},
    };
    int worst = 0;
    for (const Fixture& f : fixtures) {
        u128 N = static_cast<u128>(f.p) * static_cast<u128>(f.q);
        std::cout << "fixture=" << f.label << " ";
        int code = run_one(N, kDefaultNodeLimit);
        if (code != 0) worst = code;
    }
    return worst;
}

int run_self_test() {
    // solve_linear_mod10 against brute force for every a, rhs.
    for (int64_t a = 0; a <= 9; ++a) {
        for (int64_t rhs = -20; rhs <= 20; ++rhs) {
            Mod10Solutions sols = solve_linear_mod10(a, rhs);
            std::vector<uint64_t> brute;
            for (uint64_t dq = 0; dq <= 9; ++dq) {
                int64_t lhs = static_cast<int64_t>(a * static_cast<int64_t>(dq));
                if (((lhs - rhs) % 10 + 10) % 10 == 0) brute.push_back(dq);
            }
            bool same = sols.count == brute.size();
            for (size_t i = 0; same && i < brute.size(); ++i) {
                same = sols.values[i] == brute[i];
            }
            if (!same) {
                std::cerr << "self-test FAILED a=" << a << " rhs=" << rhs << "\n";
                return 1;
            }
        }
    }
    // Parser boundaries.
    u128 v = 0;
    if (!parse_u128("340282366920938463463374607431768211455", v) ||
        v != kU128Max) {
        std::cerr << "self-test FAILED parse max\n";
        return 1;
    }
    if (parse_u128("340282366920938463463374607431768211456", v) ||
        parse_u128("-5", v) || parse_u128("12a3", v) || parse_u128("", v)) {
        std::cerr << "self-test FAILED parse rejection\n";
        return 1;
    }
    // isqrt spot checks, including near the top of the range.
    if (isqrt_u128(0) != 0 || isqrt_u128(1) != 1 || isqrt_u128(2) != 1 ||
        isqrt_u128(1000006000009ULL) != 1000003) {
        std::cerr << "self-test FAILED isqrt small\n";
        return 1;
    }
    u128 r = isqrt_u128(kU128Max);
    if (r > kU128Max / r || (r + 1) <= kU128Max / (r + 1)) {
        std::cerr << "self-test FAILED isqrt max\n";
        return 1;
    }
    std::cout << "self-test PASS\n";
    return 0;
}

void print_usage() {
    std::cerr
        << "usage:\n"
        << "  AA_reconstructor128 <N> [--node-limit <count>]\n"
        << "  AA_reconstructor128 --node-limit <count>   (reads N from stdin)\n"
        << "  AA_reconstructor128 -                     (reads N from stdin)\n"
        << "  AA_reconstructor128 --fixtures            (original 4 fixtures)\n"
        << "  AA_reconstructor128 --self-test\n"
        << "exit codes: 0 found, 1 not found, 2 node-limit abort, "
           "3 input error\n";
}

}  // namespace

int main(int argc, char** argv) {
    std::string n_text;
    bool have_n = false;
    uint64_t node_limit = kDefaultNodeLimit;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--fixtures") {
            if (argc != 2) { print_usage(); return 3; }
            return run_fixtures();
        }
        if (arg == "--self-test") {
            if (argc != 2) { print_usage(); return 3; }
            return run_self_test();
        }
        if (arg == "--node-limit") {
            if (i + 1 >= argc || !parse_u64(argv[++i], node_limit)) {
                std::cerr << "error: invalid --node-limit value\n";
                return 3;
            }
            continue;
        }
        if (arg == "-") {
            continue;  // explicit stdin
        }
        if (!arg.empty() && arg[0] == '-' && arg.size() > 1 &&
            !(arg[1] >= '0' && arg[1] <= '9')) {
            std::cerr << "error: unknown option " << arg << "\n";
            print_usage();
            return 3;
        }
        if (have_n) {
            std::cerr << "error: multiple N values given\n";
            return 3;
        }
        n_text = arg;
        have_n = true;
    }

    if (!have_n) {
        std::string line;
        if (!std::getline(std::cin, line)) {
            std::cerr << "error: no N provided\n";
            print_usage();
            return 3;
        }
        n_text = trim(line);
    }

    u128 N = 0;
    if (!parse_u128(n_text, N)) {
        std::cerr << "error: N is not a decimal integer in [0, 2^128-1]\n";
        return 3;
    }
    return run_one(N, node_limit);
}
