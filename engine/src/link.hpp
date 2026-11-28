#pragma once

#include <cstdint>
#include <vector>
#include "packet.hpp"
#include "json_io.hpp"

// Represents a packet transmission or arrival event across the simulated wireless link.
struct TransmissionEvent {
    uint16_t busId;
    uint32_t seq;
    int sentTick;
    int arrivalTick;
    bool corrupted;
    bool isDuplicate;
    Packet packet;
    std::vector<uint8_t> rawBytes; // Actual 22 bytes sent over the wire
};

class LinkModel {
public:
    static bool inOutage(const LinkConfig& link, int tick);

    // Simulates one transmission attempt of packet across link.
    // If lost or in outage, returns empty vector.
    // Otherwise, returns primary arrival event (with possible bit flips if corrupted),
    // and if duplicated, also appends duplicate arrival event.
    static std::vector<TransmissionEvent> transmit(
        uint64_t masterSeed,
        const LinkConfig& link,
        uint16_t busId,
        uint32_t seq,
        int sentTick,
        int attempt,
        int maxTicks
    );
};
