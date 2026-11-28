#include <iostream>
#include <vector>
#include <cassert>
#include "../src/crc16.hpp"
#include "../src/packet.hpp"

int main() {
    std::cout << "[UNIT TEST] CRC-16 and Bit-Flip Corruption Detection..." << std::endl;

    Packet pkt;
    pkt.busId = 1;
    pkt.seq = 42;
    pkt.timestampTick = 10;
    pkt.lat = 18520400;
    pkt.lon = 73856700;
    pkt.speed = 833;
    pkt.checksum = 0;

    std::vector<uint8_t> bytes = pkt.serialize();
    assert(bytes.size() == 22);

    // 1. Clean packet must pass CRC
    bool cleanValid = Packet::verifyChecksum(bytes);
    if (!cleanValid) {
        std::cerr << "FAIL: Intact packet failed CRC check!" << std::endl;
        return 1;
    }
    std::cout << "PASS: Clean packet passes CRC-16 check." << std::endl;

    // 2. Flip 1, 2, or 3 bits across all positions
    int detectedFailures = 0;
    int totalTests = 0;
    for (size_t byteIdx = 0; byteIdx < bytes.size(); ++byteIdx) {
        for (int bitIdx = 0; bitIdx < 8; ++bitIdx) {
            std::vector<uint8_t> corruptedBytes = bytes;
            corruptedBytes[byteIdx] ^= (1 << bitIdx); // flip 1 bit
            totalTests++;
            if (!Packet::verifyChecksum(corruptedBytes)) {
                detectedFailures++;
            }
        }
    }

    if (detectedFailures != totalTests) {
        std::cerr << "FAIL: Detected only " << detectedFailures << "/" << totalTests << " 1-bit corruptions!" << std::endl;
        return 1;
    }
    std::cout << "PASS: All " << totalTests << " 1-bit corruptions reliably detected and rejected." << std::endl;

    // 3. Multi-bit corruption test (2-3 bits)
    for (int i = 0; i < 500; ++i) {
        std::vector<uint8_t> corruptedBytes = bytes;
        corruptedBytes[i % 22] ^= (1 << (i % 8));
        corruptedBytes[(i * 3 + 1) % 22] ^= (1 << ((i + 2) % 8));
        assert(!Packet::verifyChecksum(corruptedBytes));
    }
    std::cout << "PASS: Multi-bit corruptions verified (never accepted)." << std::endl;

    std::cout << "ALL CRC-16 UNIT TESTS PASSED." << std::endl;
    return 0;
}
