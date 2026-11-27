#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
int decode_temperature(const uint8_t *, size_t, int *);

int main(void) {
    unsigned checks = 0;
    for (unsigned sample = 0; sample < 256; ++sample) {
        uint8_t frame[] = {0x54, (uint8_t)sample, (uint8_t)(0x54 ^ sample)};
        int value = 0;
        if (!decode_temperature(frame, 3, &value) || value != (int)sample - 40) return 1;
        ++checks;
        for (size_t len = 0; len < 3; ++len) {
            if (decode_temperature(frame, len, &value)) return 1;
            ++checks;
        }
        frame[2] ^= 1;
        if (decode_temperature(frame, 3, &value)) return 1;
        ++checks;
    }
    printf("%u\n", checks);
    return 0;
}
