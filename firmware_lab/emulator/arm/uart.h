#ifndef SENTINEL_UART_H
#define SENTINEL_UART_H
#include <stdint.h>
static inline void uart_write(const char *text) {
    volatile uint32_t *const uart = (volatile uint32_t *)0x40004000u;
    uart[2] = 1u;
    while (*text) {
        while (uart[1] & 1u) { }
        uart[0] = (unsigned char)*text++;
    }
}
#endif
