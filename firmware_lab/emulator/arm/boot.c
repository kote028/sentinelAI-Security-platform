#include "uart.h"
#include "monocypher-ed25519.h"
#include "trust.h"

#define CANDIDATE ((const uint8_t *)0x00100000u)
#define SIGNATURE ((const uint8_t *)0x00110000u)

/* Only the operator-built candidate with this exact, build-time length is valid. */
__attribute__((noreturn))
void reset(void) {
    uart_write("SentinelAI boot: checking Ed25519 signature\n");
    if (crypto_ed25519_check(SIGNATURE, trusted_public_key, CANDIDATE, IMAGE_LENGTH) == 0) {
        uart_write("SentinelAI boot: signature accepted\n");
        void (*entry)(void) = (void (*)(void))(0x00100000u | 1u);
        entry();
    } else {
        uart_write("SentinelAI boot: signature rejected\n");
    }
    for (;;) { __asm volatile("wfi"); }
}

__attribute__((used, section(".vectors")))
const uintptr_t initial_vectors[] = {0x20010000u, (uintptr_t)&reset};

/* Freestanding ABI routine used by Clang to initialise temporary arrays. */
void __aeabi_memclr4(void *dst, size_t bytes) {
    volatile uint8_t *out = dst;
    while (bytes--) *out++ = 0;
}
