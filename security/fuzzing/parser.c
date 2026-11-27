/* Fixed educational parser, tested against the documented finite domain. */
#include <stddef.h>
#include <stdint.h>

int decode_temperature(const uint8_t *frame, size_t length, int *value) {
    if (frame == NULL || value == NULL || length != 3) return 0;
    if (frame[0] != 0x54 || frame[2] != (uint8_t)(frame[0] ^ frame[1])) return 0;
    *value = (int)frame[1] - 40;
    return 1;
}
