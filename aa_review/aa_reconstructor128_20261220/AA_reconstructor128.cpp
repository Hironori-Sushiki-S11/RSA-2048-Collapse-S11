#include <iostream>
#include <vector>
#include <cstdint>
#include <string>
#include <cmath>
#include <algorithm>
#include <chrono>
#include <iomanip>

using u128 = unsigned __int128;

std::string to_string_u128(u128 v) {
    if (v == 0) return "0";
    std::string s;
    while (v > 0) {
        s.push_back(static_cast<char>('0' + (v % 10)));
        v /= 10;
    }
    std::reverse(s.begin(), s.end());
    return s;
}

u128 isqrt_u128(u128 n) {
    if (n == 0) return 0;
    u128 x = static_cast<u128>(std::sqrt(static_cast<long double>(n)));
    while ((x + 1) <= n / (x + 1)) x++;
    while (x > n / x) x--;
    return x;
}

struct ReconStats {
    uint64_t visited_nodes = 0;
    uint64_t pruned_by_scale = 0;
    uint64_t pruned_by_overshoot = 0;
    bool found = false;
    u128 p = 0;
    u128 q = 0;
};

class AAReconstructor128 {
public:
    explicit AAReconstructor128(u128 target_N, uint64_t node_limit = 2000000)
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
            pow10_.push_back(pow10_.back() * 10);
        }
    }

    ReconStats run() {
        stats_ = {};
        aborted_ = false;
        dfs(0, 0, 0);
        return stats_;
    }

    bool was_aborted() const { return aborted_; }

private:
    u128 N_;
    uint64_t node_limit_;
    bool aborted_ = false;
    std::vector<uint8_t> digits_;
    std::vector<u128> pow10_;
    u128 limit_p_ = 0;
    size_t max_len_ = 0;
    ReconStats stats_;

    void dfs(size_t k, u128 p_lo, u128 q_lo) {
        if (stats_.found || aborted_) return;
        stats_.visited_nodes++;
        if (stats_.visited_nodes > node_limit_) {
            aborted_ = true;
            return;
        }

        if (p_lo > limit_p_) {
            stats_.pruned_by_scale++;
            return;
        }
        if (k >= max_len_ || k >= 38) return;

        u128 p10 = pow10_[k];
        u128 base_prod = p_lo * q_lo;
        uint64_t existing_col = static_cast<uint64_t>((base_prod / p10) % 10);
        uint8_t target_d = digits_[k];

        uint64_t p0 = static_cast<uint64_t>(p_lo % 10);
        uint64_t q0 = static_cast<uint64_t>(q_lo % 10);

        uint64_t start_d = (k == 0) ? 1 : 0;
        for (uint64_t dp = start_d; dp <= 9; ++dp) {
            u128 next_p = p_lo + static_cast<u128>(dp) * p10;
            if (next_p > limit_p_) {
                stats_.pruned_by_scale++;
                continue;
            }

            for (uint64_t dq = start_d; dq <= 9; ++dq) {
                u128 next_q = q_lo + static_cast<u128>(dq) * p10;

                uint64_t cross = (k == 0)
                    ? (dp * dq)
                    : (existing_col + dp * q0 + dq * p0);

                if ((cross % 10) != target_d) {
                    continue;
                }

                if (next_p > 0 && next_q > N_ / next_p) {
                    stats_.pruned_by_overshoot++;
                    continue;
                }

                if (next_p > 1 && next_q > 1 && next_p * next_q == N_) {
                    stats_.found = true;
                    stats_.p = std::min(next_p, next_q);
                    stats_.q = std::max(next_p, next_q);
                    return;
                }

                dfs(k + 1, next_p, next_q);
                if (stats_.found || aborted_) return;
            }
        }
    }
};

void run_test(const std::string& label, u128 true_p, u128 true_q) {
    u128 N = true_p * true_q;
    auto t0 = std::chrono::steady_clock::now();

    AAReconstructor128 recon(N, 2000000);
    ReconStats st = recon.run();

    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();

    std::cout << "=== " << label << " ===\n"
              << " N = " << to_string_u128(N)
              << " (true: " << to_string_u128(true_p) << " x " << to_string_u128(true_q) << ")\n"
              << " Ratio q/p= " << std::fixed << std::setprecision(2)
              << (static_cast<long double>(true_q) / static_cast<long double>(true_p)) << "\n"
              << " Result = " << (st.found ? "RECONSTRUCTED" :
                                  (recon.was_aborted() ? "ABORTED (node limit)" : "NOT FOUND")) << "\n";
    if (st.found) {
        std::cout << " Recovered= " << to_string_u128(st.p) << " x " << to_string_u128(st.q)
                  << " (exact check: " << ((st.p * st.q == N) ? "OK" : "NG") << ")\n";
    }
    std::cout << " Nodes = " << st.visited_nodes
              << " | Scale pruned: " << st.pruned_by_scale
              << " | Overshoot pruned: " << st.pruned_by_overshoot << "\n"
              << " Elapsed = " << std::fixed << std::setprecision(3) << ms << " ms\n\n";
}

int main() {
    // Compare semiprimes of similar size with different factor balance.
    run_test("Balanced (about 13 digits, q/p ~ 1)", 1000003, 1000033);
    run_test("Unbalanced A (about 13 digits, 5d x 9d)", 10007, 100000007);
    run_test("Unbalanced B (about 13 digits, 4d x 10d)", 1009, 1000000007);
    run_test("Unbalanced C (about 13 digits, 3d x 11d)", 101, 10000000019ULL);

    return 0;
}
