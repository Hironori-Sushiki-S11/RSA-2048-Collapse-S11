#include <iostream>
#include <vector>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <chrono>
#include <iomanip>

struct AxisState {
    uint64_t mod;
    uint64_t rem;
};

struct BoundarySignature {
    std::string top_prefix;
    uint64_t length = 0;
    uint64_t pos_sum = 0;
};

struct Observation {
    BoundarySignature boundary;
    std::vector<uint64_t> residues;
};

// 一般N相当の非破壊フルストリーム（中間ジャンプなし・全100億桁を逐次生成）
struct FullDigitStream {
    uint64_t total_digits;
    uint64_t base_seed;
    uint32_t top8_value;

    template <typename Callback>
    void scan(Callback&& cb, const std::string& label) const {
        auto t_start = std::chrono::steady_clock::now();

        // 先頭8桁（上位桁のスケール境界）
        uint32_t v = top8_value;
        uint8_t top[8];
        for (int i = 7; i >= 0; --i) {
            top[i] = static_cast<uint8_t>(v % 10);
            v /= 10;
        }
        for (uint64_t i = 0; i < 8 && i < total_digits; ++i) {
            cb(i, top[i]);
        }

        // 9桁目以降：全桁を逐次生成して走査
        uint64_t x = base_seed;
        const uint64_t report_step = total_digits / 10; // 10%ごとに進捗表示
        for (uint64_t i = 8; i < total_digits; ++i) {
            x = x * 6364136223846793005ULL + 1442695040888963407ULL;
            uint8_t d = static_cast<uint8_t>((x >> 60) % 10);
            cb(i, d);

            if (report_step > 0 && (i + 1) % report_step == 0) {
                auto t_now = std::chrono::steady_clock::now();
                double sec = std::chrono::duration<double>(t_now - t_start).count();
                uint64_t pct = ((i + 1) * 100) / total_digits;
                std::cout << "  [" << label << "] " << pct << "% ("
                          << (i + 1) << " digits) - " << std::fixed << std::setprecision(1)
                          << sec << "s" << std::endl;
            }
        }
    }
};

Observation observe_full(const FullDigitStream& stream,
                         const std::vector<uint64_t>& axes,
                         bool capture_boundary,
                         const std::string& label) {
    std::vector<AxisState> states;
    states.reserve(axes.size());
    for (uint64_t m : axes) states.push_back({m, 0});

    BoundarySignature bsig;
    const uint64_t POS_MOD = 1000000007ULL;

    stream.scan([&](uint64_t idx, uint8_t d) {
        for (auto& st : states) {
            st.rem = (st.rem * 10 + d) % st.mod;
        }
        if (capture_boundary) {
            if (idx < 8) {
                bsig.top_prefix.push_back(static_cast<char>('0' + d));
            }
            bsig.length++;
            bsig.pos_sum = (bsig.pos_sum * 131ULL + (d + 1) * ((idx % 97) + 1)) % POS_MOD;
        }
    }, label);

    Observation obs;
    obs.boundary = bsig;
    obs.residues.reserve(states.size());
    for (const auto& st : states) obs.residues.push_back(st.rem);
    return obs;
}

bool is_prime(uint64_t n) {
    if (n < 2) return false;
    if (n % 2 == 0) return n == 2;
    for (uint64_t i = 3; i * i <= n; i += 2) {
        if (n % i == 0) return false;
    }
    return true;
}

uint64_t next_prime_axis(uint64_t current_max) {
    uint64_t c = (current_max < 2) ? 2 : (current_max % 2 == 0 ? current_max + 1 : current_max + 2);
    while (!is_prime(c)) c += 2;
    return c;
}

std::string build_key(const Observation& obs, bool use_boundary) {
    std::string key;
    if (use_boundary) {
        key += "B:" + obs.boundary.top_prefix + ":" + std::to_string(obs.boundary.length)
             + ":" + std::to_string(obs.boundary.pos_sum) + "|";
    }
    for (size_t i = 0; i < obs.residues.size(); ++i) {
        if (i > 0) key += ",";
        key += std::to_string(obs.residues[i]);
    }
    return key;
}

size_t count_collision_pairs(const std::vector<std::string>& keys) {
    std::unordered_map<std::string, size_t> freq;
    for (const auto& k : keys) freq[k]++;

    size_t pairs = 0;
    for (const auto& kv : freq) {
        if (kv.second > 1) pairs += kv.second * (kv.second - 1) / 2;
    }
    return pairs;
}

int main() {
    const uint32_t M = 9699690U; // LCM(2,3,5,7,11,13,17,19)
    std::vector<uint64_t> active_axes = {2, 3, 5, 7, 11, 13, 17, 19};

    // 100億桁（10^10）フル走査
    const uint64_t DIGITS = 10000000000ULL;

    std::vector<FullDigitStream> targets = {
        {DIGITS, 101, 10000000U + 0 * M},
        {DIGITS, 101, 10000000U + 1 * M},
        {DIGITS, 202, 10000000U + 0 * M},
        {DIGITS, 202, 10000000U + 1 * M},
        {DIGITS, 303, 10000000U + 0 * M},
        {DIGITS, 303, 10000000U + 1 * M},
        {DIGITS, 404, 10000000U + 0 * M},
        {DIGITS, 404, 10000000U + 1 * M}
    };

    const size_t n = targets.size();
    const size_t total_pairs = n * (n - 1) / 2;

    std::cout << "Starting FULL non-sparse scan: " << n << " targets x "
              << DIGITS << " digits each\n"
              << "Initial BlindSpot: " << total_pairs << " pairs\n"
              << "Injected M (LCM of 2..19): " << M << "\n\n";

    auto t0 = std::chrono::steady_clock::now();

    std::vector<Observation> obs_list;
    obs_list.reserve(n);
    for (size_t i = 0; i < n; ++i) {
        std::string label = "T" + std::to_string(i);
        std::cout << "Scanning " << label << "...\n";
        obs_list.push_back(observe_full(targets[i], active_axes, true, label));
    }

    std::cout << std::fixed << std::setprecision(2) << "\n";
    const size_t MAX_LOOPS = 4;
    for (size_t step = 0; step < MAX_LOOPS; ++step) {
        std::vector<std::string> keys_mod_only, keys_with_boundary;
        keys_mod_only.reserve(n);
        keys_with_boundary.reserve(n);

        for (const auto& obs : obs_list) {
            keys_mod_only.push_back(build_key(obs, false));
            keys_with_boundary.push_back(build_key(obs, true));
        }

        size_t col_mod = count_collision_pairs(keys_mod_only);
        size_t col_bnd = count_collision_pairs(keys_with_boundary);

        double red_mod = 100.0 * (total_pairs - col_mod) / total_pairs;
        double red_bnd = 100.0 * (total_pairs - col_bnd) / total_pairs;

        std::cout << "[Loop " << step << " | axes=" << active_axes.size()
                  << " | last=" << active_axes.back() << "]\n"
                  << "  Mod-only    : remaining=" << col_mod << " pairs  (BlindSpot reduced: " << red_mod << "%)\n"
                  << "  +Boundary   : remaining=" << col_bnd << " pairs  (BlindSpot reduced: " << red_bnd << "%)\n";

        if (col_bnd == 0) {
            std::cout << "-> Early exit: +Boundary resolved all pairs at Loop " << step << " (skipped extra 100B scan)\n";
            break;
        }

        uint64_t new_axis = next_prime_axis(active_axes.back());
        active_axes.push_back(new_axis);
        for (size_t i = 0; i < n; ++i) {
            auto delta = observe_full(targets[i], {new_axis}, false, "T" + std::to_string(i) + "_re");
            obs_list[i].residues.push_back(delta.residues[0]);
        }
    }

    auto t1 = std::chrono::steady_clock::now();
    double sec = std::chrono::duration<double>(t1 - t0).count();
    std::cout << "\nTotal Elapsed: " << sec << " s (" << (sec / 3600.0) << " hours)\n";
    return 0;
}
