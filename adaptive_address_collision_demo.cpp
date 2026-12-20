#include <chrono>
#include <cstdint>
#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>

struct AxisState {
    uint64_t mod;
    uint64_t rem;
};

struct DigitStream {
    uint64_t total_digits;
    uint64_t seed;
    uint64_t tail_delta;  // Local structure difference used for collision tests (normally 0)

    template <typename Callback>
    void scan_blocks(Callback&& cb) const {
        uint64_t x = seed;
        uint64_t rem_digits = total_digits;
        bool first = true;

        while (rem_digits > 0) {
            uint64_t chunk_len = (rem_digits >= 18) ? 18 : rem_digits;
            uint64_t val = 0;
            uint64_t pow10 = 1;

            for (uint64_t j = 0; j < chunk_len; ++j) {
                x = x * 6364136223846793005ULL + 1442695040888963407ULL;
                uint8_t d = static_cast<uint8_t>((x >> 60) % 10);
                if (first && j == 0 && d == 0) d = 1;
                val = val * 10 + d;
                pow10 *= 10;
            }
            first = false;
            rem_digits -= chunk_len;

            if (rem_digits == 0 && tail_delta > 0) {
                val += tail_delta;
            }
            cb(val, pow10);
        }
    }
};

std::vector<uint64_t> observe_stream(const DigitStream& stream, const std::vector<uint64_t>& axes) {
    std::vector<AxisState> states;
    states.reserve(axes.size());
    for (uint64_t m : axes) {
        states.push_back({m, 0});
    }

    stream.scan_blocks([&](uint64_t val, uint64_t pow10) {
        for (auto& st : states) {
            st.rem = (static_cast<__uint128_t>(st.rem) * pow10 + val) % st.mod;
        }
    });

    std::vector<uint64_t> sig;
    sig.reserve(states.size());
    for (const auto& st : states) {
        sig.push_back(st.rem);
    }
    return sig;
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
    uint64_t candidate = (current_max < 2) ? 2 : (current_max % 2 == 0 ? current_max + 1 : current_max + 2);
    while (!is_prime(candidate)) {
        candidate += 2;
    }
    return candidate;
}

std::string sig_to_key(const std::vector<uint64_t>& sig) {
    std::string key;
    for (size_t i = 0; i < sig.size(); ++i) {
        if (i > 0) key += ",";
        key += std::to_string(sig[i]);
    }
    return key;
}

int main() {
    // Initial axes: 2, 3, 5, 7, 11; product L = 2310
    std::vector<uint64_t> active_axes = {2, 3, 5, 7, 11};
    const uint64_t DIGITS = 10000000000ULL;  // 10 billion digits
    const uint64_t L_BASE = 2310ULL;

    // Streams with the same seed and differences that are multiples of L_BASE
    std::vector<DigitStream> targets = {
        {DIGITS, 101, 0},
        {DIGITS, 101, L_BASE},
        {DIGITS, 101, L_BASE * 13},
        {DIGITS, 101, L_BASE * 13 * 17},
        {DIGITS, 202, 0},
        {DIGITS, 303, 0}
    };

    std::vector<std::vector<uint64_t>> signatures(targets.size());
    auto t0 = std::chrono::steady_clock::now();

    // Layer 1: initial five-axis observation
    for (size_t i = 0; i < targets.size(); ++i) {
        signatures[i] = observe_stream(targets[i], active_axes);
    }

    // Layer 2: add the smallest new axis only for colliding targets
    const size_t MAX_LOOPS = 16;
    for (size_t step = 0; step < MAX_LOOPS; ++step) {
        std::unordered_map<std::string, std::vector<size_t>> buckets;
        for (size_t i = 0; i < signatures.size(); ++i) {
            buckets[sig_to_key(signatures[i])].push_back(i);
        }

        std::vector<size_t> colliding_indices;
        for (const auto& kv : buckets) {
            if (kv.second.size() > 1) {
                colliding_indices.insert(colliding_indices.end(), kv.second.begin(), kv.second.end());
            }
        }

        std::cout << "[Loop " << step << "] axes=" << active_axes.size()
                  << " last_axis=" << active_axes.back()
                  << " colliding_targets=" << colliding_indices.size() << "\n";

        if (colliding_indices.empty()) {
            std::cout << "-> All targets separated with zero collisions\n";
            break;
        }

        uint64_t new_axis = next_prime_axis(active_axes.back());
        active_axes.push_back(new_axis);

        // Append the new-axis observation only for colliding targets
        for (size_t idx : colliding_indices) {
            auto r = observe_stream(targets[idx], {new_axis});
            signatures[idx].push_back(r[0]);
        }
    }

    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    std::cout << "Elapsed: " << ms << " ms\n";
    return 0;
}
