# Local measurements
Measured with Python 3.14.10 on x86-64. Each service first ran once to warm local caches. Sequential timings use perf_counter_ns and exclude HTTP, database persistence and rendering. The telemetry scan had Cppcheck and the bundled rules available. The SBOM timing includes file reading and manifest digest validation. Syft catalog generation takes place separately.

| Operation | Repetitions | Median wall time |
|---|---:|---:|
| Static review of telemetry.c | 20 | 12.592 ms |
| Logistic inference on telemetry.c | 100 | 0.023 ms |
| Seven host-side boot trials | 10 | 35.362 ms |
| Bundled ELF inspection | 50 | 0.207 ms |
| Validated SBOM snapshot read | 50 | 0.044 ms |

Run `python -m benchmarks.measure` from the repository root to repeat on another machine. Tool availability changes the workload. No multi-client load capacity is established by these measurements. [Raw observations](../reports/benchmarks.json)

Run `python -m benchmarks.parser_coverage` with matching GCC and gcov versions to instrument the bundled parser. Its 1,280 contract checks exercised all five executable lines and seven of ten instrumented branches in GCC 16.2.1. This measurement covers one function and one fixed workload. [Coverage record and input hashes](../reports/parser-coverage.json)
