# Quantulate-X Benchmarks

A dedicated repository for reproducible performance measurements across the
Quantulate-X toolchain. Benchmark harnesses live here rather than inside the
individual implementation repositories.

## Current targets

- **QSim CPU stabilizer backend** — Clifford width/depth scaling, repeated Z
  measurement, multi-shot aggregation, and detailed-result versus aggregated-count APIs.
- **QCI representation boundary** — direct in-process validation versus rkyv archive and rkyv encode, validated zero-copy access, decode, and round-trip costs; archive and rkyv archive byte sizes are emitted for each circuit size.

QSim dependencies are pinned to immutable Git commits in `Cargo.toml`. The
main workload suites use the current QSim revision. The measurement-cache
comparison intentionally builds two historical revisions side by side:
`c4d11f9` (the leading-pivot implementation immediately before basis caching)
and `0e35c4b` (the cached implementation). Both run the same circuit builders,
seeds, and benchmark harness. This is a focused revision comparison, not a
claim that every difference between arbitrary QSim revisions is attributable
to one optimization.

## Run locally

Requirements: a stable Rust toolchain.

```sh
cargo bench --bench qsim
cargo bench --bench qci
```

Criterion stores local measurements under `target/criterion/`. Compare runs
on the same machine, with the same toolchain, power profile, and background
load. Do not compare absolute timings from different machines as if they were
directly equivalent.

## Benchmark suites

| Suite | Workload | What it measures |
| --- | --- | --- |
| `qci/in_process_vs_rkyv archive_boundary` | 16, 256, and 2,048 one-qubit gates | Direct typed validation; rkyv archive encode/decode/round-trip; rkyv encode, validated zero-copy access, decode-plus-validation, and round-trip. Archive and rkyv archive byte sizes are printed for each workload |
| `qsim/tableau_construction` | Construct and drop a simulator at 16 through 4,096 qubits | Tableau and measurement-workspace allocation/initialization |
| `qsim/empty_circuit_baseline` | Run an empty circuit at 16 through 4,096 qubits | End-to-end validation, initialization, and result construction baseline |
| `qsim/clifford_execution` | H/S on every qubit and a nearest-neighbour CZ chain; 16 through 2,048 qubits | Width scaling of tableau initialization and Clifford gate execution |
| `qsim/clifford_depth` | 64 qubits; 1, 4, 16, or 64 repeated Clifford layers | Runtime growth with circuit depth at fixed width |
| `qsim/repeated_measurement` | H followed by 8, 64, or 256 Z measurements of the same qubit | First stochastic measurement followed by deterministic measurements and workspace reuse |
| `qsim/deterministic_measurement_width` | GHZ preparation and measurement at 16, 64, 256, 512, and 1,024 qubits | Width scaling across one stochastic and subsequent deterministic measurements |
| `qsim/shot_aggregation` | GHZ preparation and measurement; 256 shots at 4, 16, 64 qubits | Multi-shot execution and aggregated classical outcomes |
| `qsim/shot_result_mode` | 16-qubit GHZ workload; 256 shots | Detailed per-shot results versus aggregated counts |
| `qsim/measurement_cache_comparison` | Repeated measurements (8/64/256) and GHZ measurement (16/64/256 qubits), both QSim revisions | Before/after comparison of deterministic measurement basis caching |

The cache comparison includes two separately compiled QSim revisions in one Criterion process. Compare matching workload IDs only; the cache-disabled revision is the pre-cache baseline and the cache-enabled revision contains the reusable deterministic-measurement basis. Both use the same QCI dependency, circuit construction, seed, and harness.

These are workload-specific measurements, not universal performance claims.
The constructor benchmark includes allocation and destruction. The empty-circuit
benchmark still includes QCI validation and result construction; it is an
end-to-end baseline, not a direct measurement of an internal function. Do not
subtract its result mechanically from another benchmark and interpret the
remainder as pure gate time. The Clifford workload does not characterize
non-Clifford simulation, and the GHZ workload has a particularly small number
of distinct measurement outcomes.

## CI

Pushes and pull requests run formatting, linting, tests, and benchmark
compilation. Actual timing runs are manual because shared CI machines are not
a stable basis for performance comparisons.

Use the **Run benchmarks** workflow when a timing sample is needed. The default
`cache-comparison` suite runs only the before/after measurement-cache workloads;
select `qci` to run the QCI boundary-cost suite, or `all` to run every QSim and QCI suite. The focused run also generates
`benchmark-analysis.md` from Criterion's `mean` estimates and includes it in the
artifact. The report shows mean timings, speedup ratios, and conservative
interval arithmetic over each estimate's confidence interval. That interval is
not a paired confidence interval or a significance test. The analysis script
can also be run locally with `python3 scripts/compare_criterion.py` after a
focused benchmark run. It stores Criterion's output as a workflow artifact.
Record the QSim revision, benchmark repository revision, Rust toolchain, runner
information, and workflow URL when publishing or comparing results.

## Result interpretation

- Treat Criterion estimates and confidence intervals as measurements, not
  guarantees.
- Keep workload definitions and seeds fixed when comparing QSim revisions.
- Use repeated runs to identify noise and regressions.
- Memory usage is not currently measured by these Criterion suites; add a
  separate memory profiler track rather than inferring memory from elapsed time.
