#include "link.hpp"
#include "rng.hpp"
#include "crc16.hpp"

bool LinkModel::inOutage(const LinkConfig& link, int tick) {
    return link.outage.enabled && (tick >= link.outage.startTick && tick <= link.outage.endTick);
}

std::vector<TransmissionEvent> LinkModel::transmit(
    uint64_t masterSeed,
    const LinkConfig& link,
    uint16_t busId,
    uint32_t seq,
    int sentTick,
    int attempt,
    int maxTicks
) {
    std::vector<TransmissionEvent> events;

    // 1. Loss check (or outage)
    // Loss stream = 0
    DeterministicRng rngLoss(masterSeed, busId, seq, attempt, 0);
    if (inOutage(link, sentTick) || (rngLoss.uniform() < link.loss)) {
        return events; // Lost
    }

    // 2. Delay & Jitter
    // Jitter stream = 1
    DeterministicRng rngJitter(masterSeed, busId, seq, attempt, 1);
    int jitter = rngJitter.uniformInt(0, link.jitterTicks);
    int arrivalTick = sentTick + link.delayTicks + jitter;

    // Build intact packet
    Packet pkt;
    pkt.busId = busId;
    pkt.seq = seq;
    pkt.timestampTick = static_cast<uint32_t>(sentTick);
    pkt.lat = 18520400 + static_cast<int32_t>(seq * 100);
    pkt.lon = 73856700 + static_cast<int32_t>(seq * 150);
    pkt.speed = 833; // ~30 km/h in cm/s
    pkt.checksum = 0; // Calculated during serialize()

    std::vector<uint8_t> bytes = pkt.serialize();
    // Update pkt.checksum from the serialized bytes
    pkt.checksum = (static_cast<uint16_t>(bytes[20]) << 8) | bytes[21];

    // 3. Corruption check
    // Corruption stream = 2
    DeterministicRng rngCorrupt(masterSeed, busId, seq, attempt, 2);
    bool corrupted = (rngCorrupt.uniform() < link.corrupt);

    if (corrupted) {
        // Flip 1 to 3 random bits in the 22-byte packet
        DeterministicRng rngBits(masterSeed, busId, seq, attempt, 5);
        int numBits = rngBits.uniformInt(1, 3);
        for (int i = 0; i < numBits; ++i) {
            int byteIdx = rngBits.uniformInt(0, static_cast<int>(bytes.size()) - 1);
            int bitIdx = rngBits.uniformInt(0, 7);
            bytes[byteIdx] ^= (1 << bitIdx);
        }
        // Packet struct deserialized from corrupted bytes
        Packet::deserialize(bytes, pkt);
    }

    TransmissionEvent primary;
    primary.busId = busId;
    primary.seq = seq;
    primary.sentTick = sentTick;
    primary.arrivalTick = arrivalTick;
    primary.corrupted = corrupted;
    primary.isDuplicate = false;
    primary.packet = pkt;
    primary.rawBytes = bytes;
    events.push_back(primary);

    // 4. Duplicate check
    // Duplicate stream = 3
    if (!corrupted && link.duplicate > 0.0) {
        DeterministicRng rngDup(masterSeed, busId, seq, attempt, 3);
        if (rngDup.uniform() < link.duplicate) {
            // Duplicate copy arrives 1 to 3 ticks later
            DeterministicRng rngDupDelay(masterSeed, busId, seq, attempt, 4);
            int maxDupJitter = (link.jitterTicks > 1) ? link.jitterTicks : 3;
            int dupDelay = rngDupDelay.uniformInt(1, maxDupJitter);
            int dupArrival = arrivalTick + dupDelay;
            if (dupArrival < maxTicks) {
                TransmissionEvent dupEv = primary;
                dupEv.arrivalTick = dupArrival;
                dupEv.isDuplicate = true;
                events.push_back(dupEv);
            }
        }
    }

    return events;
}
