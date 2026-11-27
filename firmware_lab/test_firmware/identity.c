/* Freestanding image data for inspection. No start-up code or I/O. */
const char sentinel_identity[] = "SentinelAI sensor fixture v1";
unsigned long protocol_version(void) { return 1; }
