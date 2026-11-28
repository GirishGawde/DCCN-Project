#ifndef JSON_IO_HPP
#define JSON_IO_HPP

#include <string>
#include <vector>
#include <map>
#include <cstdint>

struct OutageConfig {
    bool enabled;
    int startTick;
    int endTick;
};

struct LinkConfig {
    double loss;       // 0.0 - 0.60
    int delayTicks;    // 0 - 10
    int jitterTicks;   // 0 - 10
    double corrupt;    // 0.0 - 0.30
    double duplicate;  // 0.0 - 0.20
    OutageConfig outage;
};

struct BusConfig {
    uint16_t id;
    int startTick;
};

struct EngineInput {
    int version;
    int ticks;
    int tickSeconds;
    double routeKm;
    uint64_t seed;
    int maxAge;
    std::vector<BusConfig> buses;
    LinkConfig link;
    std::vector<std::string> strategies;
};

struct StrategyMetrics {
    double avgAgeS;
    double maxAgeS;
    double errorM;
    int deliveryPct;
    double overhead;
};

struct StrategyResult {
    std::vector<int> shown;     // seq displayed at tick t, or -1 if null
    std::vector<double> ageS;   // data age in seconds at tick t
    StrategyMetrics metrics;
};

struct PacketRecord {
    uint32_t seq;
    int sentTick;
    int arrivalTick;            // -1 if never arrived
    std::string status;         // accepted, recovered, lost, corrupted, duplicate, skipped
};

struct EngineOutput {
    int version;
    std::string engine;
    // busIdStr -> (strategyKey -> StrategyResult)
    std::map<std::string, std::map<std::string, StrategyResult>> results;
    // busIdStr -> vector<PacketRecord>
    std::map<std::string, std::vector<PacketRecord>> packets;
};

namespace JsonIO {
    /**
     * Parses JSON string from stdin into EngineInput.
     * Returns true on success.
     * On syntax or validation error, returns false and writes error message to errorMsg.
     */
    bool parseInput(const std::string& jsonStr, EngineInput& outInput, std::string& errorMsg);

    /**
     * Serializes EngineOutput struct to JSON string matching engine-interface.md §6.
     */
    std::string serializeOutput(const EngineOutput& output);
}

#endif // JSON_IO_HPP
