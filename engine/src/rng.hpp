#ifndef RNG_HPP
#define RNG_HPP

#include <cstdint>
#include <random>

/**
 * Deterministic RNG seeded from (seed, busId, seq, attempt, stream).
 * Using std::mt19937_64 ensures 64-bit high quality pseudorandom sequences.
 * Consistent across all runs with the same parameters.
 */
class DeterministicRng {
public:
    static uint64_t hashCombine(uint64_t seed, uint32_t busId, uint32_t seq, uint32_t attempt, uint32_t stream) {
        // 64-bit splitmix / FNV style hash mixing
        uint64_t h = seed;
        h ^= (static_cast<uint64_t>(busId) + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2));
        h ^= (static_cast<uint64_t>(seq) + 0x517cc1b727220a95ULL + (h << 6) + (h >> 2));
        h ^= (static_cast<uint64_t>(attempt) + 0x9b05688c2b3eac11ULL + (h << 6) + (h >> 2));
        h ^= (static_cast<uint64_t>(stream) + 0xbf58476d1ce4e5b9ULL + (h << 6) + (h >> 2));
        // Murmur3 64-bit finalizer
        h ^= (h >> 33);
        h *= 0xff51afd7ed558ccdULL;
        h ^= (h >> 33);
        h *= 0xc4ceb9fe1a85ec53ULL;
        h ^= (h >> 33);
        return h;
    }

    DeterministicRng(uint64_t seed, uint32_t busId, uint32_t seq, uint32_t attempt, uint32_t stream = 0)
        : gen_(hashCombine(seed, busId, seq, attempt, stream)) {}

    double uniform() {
        std::uniform_real_distribution<double> dist(0.0, 1.0);
        return dist(gen_);
    }

    int uniformInt(int minVal, int maxVal) {
        if (minVal >= maxVal) return minVal;
        std::uniform_int_distribution<int> dist(minVal, maxVal);
        return dist(gen_);
    }

private:
    std::mt19937_64 gen_;
};

#endif // RNG_HPP
