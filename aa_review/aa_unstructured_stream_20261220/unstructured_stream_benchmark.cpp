#include <iostream>
#include <vector>
#include <cstdint>
#include <map>
#include <chrono>
#include <iomanip>

using u64 = uint64_t;
using u32 = uint32_t;

// 非構造ストリーム生成器（SplitMix64 ベースの決定論的疑似乱数桁 0..9）
// Patch や特定位置の細工は一切なし。全桁を均等に生成しながら 1 桁ずつ流す。
struct UnstructuredStream {
    u64 state;
    explicit UnstructuredStream(u64 seed) : state(seed) {}

    inline uint8_t next_digit() {
        u64 z = (state += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return static_cast<uint8_t>((z ^ (z >> 31)) % 10ULL);
    }
};

// 全ストリームを指定された軸リストで「1パス・定数メモリ」観測
// 返り値: 各ストリームの剰余ベクトル sigs[stream_idx][axis_idx]
std::vector<std::vector<u64>> scan_streams_one_pass(
    const std::vector<u64>& seeds,
    u64 total_digits,
    const std::vector<u64>& axes) {
    const size_t n_streams = seeds.size();
    const size_t n_axes = axes.size();
    std::vector<std::vector<u64>> acc(n_streams, std::vector<u64>(n_axes, 0));

    for (size_t i = 0; i < n_streams; ++i) {
        UnstructuredStream st(seeds[i]);
        auto& row = acc[i];
        for (u64 d = 0; d < total_digits; ++d) {
            u64 digit = st.next_digit();
            for (size_t a = 0; a < n_axes; ++a) {
                u64 m = axes[a];
                row[a] = (row[a] * 10ULL + digit) % m;
            }
        }
    }
    return acc;
}

size_t count_collisions(const std::vector<std::vector<u64>>& sigs) {
    std::map<std::vector<u64>, size_t> freq;
    for (const auto& s : sigs) freq[s]++;
    size_t col = 0;
    for (const auto& kv : freq) {
        if (kv.second > 1) col += kv.second * (kv.second - 1) / 2;
    }
    return col;
}

int main() {
    // 10^7 桁（1,000万桁）で非構造ストリームをフル走査し、10^10（100億桁）へ外挿
    const u64 TOTAL_DIGITS = 10000000ULL;
    const u64 TARGET_10B   = 10000000000ULL;

    // 16本の独立した非構造ストリーム（計 120 ペア）
    std::vector<u64> seeds;
    for (u64 i = 1; i <= 16; ++i) seeds.push_back(0xA1B2C3D4E5F60000ULL + i * 7919ULL);

    // PureAA 初期8軸（非破壊・剰余のみ）
    std::vector<u64> initial_axes = {2, 3, 5, 7, 11, 13, 17, 19};
    const size_t total_pairs = seeds.size() * (seeds.size() - 1) / 2;

    std::cout << "========================================================\n"
              << "PureAA Unstructured Stream Full-Scan Benchmark\n"
              << "Special structure : NONE (no Patch, no pow_mod skip)\n"
              << "Hash used         : NONE (Pure non-destructive residues)\n"
              << "Digits / stream   : " << TOTAL_DIGITS << "\n"
              << "Streams           : " << seeds.size() << " (" << total_pairs << " pairs)\n"
              << "========================================================\n";

    auto t0 = std::chrono::steady_clock::now();
    auto sigs = scan_streams_one_pass(seeds, TOTAL_DIGITS, initial_axes);
    auto t1 = std::chrono::steady_clock::now();

    double elapsed_sec = std::chrono::duration<double>(t1 - t0).count();
    size_t collisions = count_collisions(sigs);
    double total_scanned = static_cast<double>(TOTAL_DIGITS) * seeds.size();
    double digits_per_sec = total_scanned / elapsed_sec;
    double est_10b_per_stream = static_cast<double>(TARGET_10B) / (static_cast<double>(TOTAL_DIGITS) / (elapsed_sec / seeds.size()));

    std::cout << "[Loop 0 | Initial 8 axes: {2,3,5,7,11,13,17,19}]\n"
              << "  Remaining collision pairs : " << collisions << " / " << total_pairs << "\n"
              << "  Elapsed (16 streams)      : " << std::fixed << std::setprecision(4) << elapsed_sec << " s\n"
              << "  Throughput                : " << std::setprecision(2) << (digits_per_sec / 1e6) << " M digits/s\n"
              << "  Extrapolated 10^10 digits : " << std::setprecision(2) << est_10b_per_stream << " s / stream\n"
              << "  Memory per stream         : " << (initial_axes.size() * sizeof(u64)) << " bytes\n";

    if (collisions == 0) {
        std::cout << "\nResult: EARLY EXIT at Loop 0 (BlindSpot = 0, no rescan needed)\n";
    } else {
        std::cout << "\nResult: " << collisions << " collision pairs remain -> rescan required with adaptive axis.\n";
    }

    return 0;
}
