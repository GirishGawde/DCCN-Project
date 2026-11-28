#ifndef CRC16_HPP
#define CRC16_HPP

#include <cstdint>
#include <cstddef>

/**
 * CRC-16/CCITT-FALSE implementation:
 * - Polynomial: 0x1021 (x^16 + x^12 + x^5 + 1)
 * - Initial value: 0xFFFF
 * - RefIn: false, RefOut: false
 * - XorOut: 0x0000
 * Used to detect bit corruption in 22-byte telematic packets.
 */
uint16_t crc16_ccitt_false(const uint8_t* data, size_t length);

#endif // CRC16_HPP
