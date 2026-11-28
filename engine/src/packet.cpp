#include "packet.hpp"
#include "crc16.hpp"

static void writeU16BE(uint8_t* buf, uint16_t val) {
    buf[0] = static_cast<uint8_t>((val >> 8) & 0xFF);
    buf[1] = static_cast<uint8_t>(val & 0xFF);
}

static void writeU32BE(uint8_t* buf, uint32_t val) {
    buf[0] = static_cast<uint8_t>((val >> 24) & 0xFF);
    buf[1] = static_cast<uint8_t>((val >> 16) & 0xFF);
    buf[2] = static_cast<uint8_t>((val >> 8) & 0xFF);
    buf[3] = static_cast<uint8_t>(val & 0xFF);
}

static uint16_t readU16BE(const uint8_t* buf) {
    return (static_cast<uint16_t>(buf[0]) << 8) | static_cast<uint16_t>(buf[1]);
}

static uint32_t readU32BE(const uint8_t* buf) {
    return (static_cast<uint32_t>(buf[0]) << 24) |
           (static_cast<uint32_t>(buf[1]) << 16) |
           (static_cast<uint32_t>(buf[2]) << 8)  |
           static_cast<uint32_t>(buf[3]);
}

std::vector<uint8_t> Packet::serialize() const {
    std::vector<uint8_t> bytes(22);
    writeU16BE(&bytes[0], busId);
    writeU32BE(&bytes[2], seq);
    writeU32BE(&bytes[6], timestampTick);
    writeU32BE(&bytes[10], static_cast<uint32_t>(lat));
    writeU32BE(&bytes[14], static_cast<uint32_t>(lon));
    writeU16BE(&bytes[18], speed);

    // Compute CRC-16 over first 20 bytes
    uint16_t crc = crc16_ccitt_false(bytes.data(), 20);
    writeU16BE(&bytes[20], crc);
    return bytes;
}

bool Packet::verifyChecksum(const std::vector<uint8_t>& bytes) {
    if (bytes.size() != 22) return false;
    uint16_t computed = crc16_ccitt_false(bytes.data(), 20);
    uint16_t embedded = readU16BE(&bytes[20]);
    return computed == embedded;
}

bool Packet::deserialize(const std::vector<uint8_t>& bytes, Packet& outPacket) {
    if (!verifyChecksum(bytes)) return false;

    outPacket.busId = readU16BE(&bytes[0]);
    outPacket.seq = readU32BE(&bytes[2]);
    outPacket.timestampTick = readU32BE(&bytes[6]);
    outPacket.lat = static_cast<int32_t>(readU32BE(&bytes[10]));
    outPacket.lon = static_cast<int32_t>(readU32BE(&bytes[14]));
    outPacket.speed = readU16BE(&bytes[18]);
    outPacket.checksum = readU16BE(&bytes[20]);
    return true;
}
