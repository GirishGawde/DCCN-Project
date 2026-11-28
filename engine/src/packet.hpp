#ifndef PACKET_HPP
#define PACKET_HPP

#include <cstdint>
#include <vector>

/**
 * 22-byte Big-Endian Telemetry Packet:
 * Offset 0:  busId (uint16_t)
 * Offset 2:  seq (uint32_t)
 * Offset 6:  timestampTick (uint32_t)
 * Offset 10: lat (int32_t, microdegrees)
 * Offset 14: lon (int32_t, microdegrees)
 * Offset 18: speed (uint16_t, cm/s)
 * Offset 20: checksum (uint16_t, CRC-16 over first 20 bytes)
 */
struct Packet {
    uint16_t busId;
    uint32_t seq;
    uint32_t timestampTick;
    int32_t lat;
    int32_t lon;
    uint16_t speed;
    uint16_t checksum;

    // Serialization & verification
    std::vector<uint8_t> serialize() const;
    static bool deserialize(const std::vector<uint8_t>& bytes, Packet& outPacket);
    static bool verifyChecksum(const std::vector<uint8_t>& bytes);
};

#endif // PACKET_HPP
