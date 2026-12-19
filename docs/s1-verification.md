# S1 reproduction record · 19 December 2026

[English guide](../experiments/sumo-omnetpp/README.md) · [Hướng dẫn tiếng Việt](../experiments/sumo-omnetpp/README.vi.md) · [GitHub Actions run](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179) · [Tested revision](https://github.com/tuanminhpham/right-to-be-seen/tree/80ed53d7e7b6b3b3833adb9ba4907e3a9e7fc2d1)

Both jobs checked out `80ed53d7e7b6b3b3833adb9ba4907e3a9e7fc2d1`, installed the system prerequisites and ran [reproduce-all.sh](../experiments/sumo-omnetpp/scripts/reproduce-all.sh) in a fresh workspace without a simulator cache. Each generated the original four demo tables and HTML page in a temporary directory, then regenerated the nine S1 tables from new simulations. **All 14 outputs matched the published files byte for byte on each platform.**

| Observed environment | [Ubuntu 22.04.5](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723531050) | [Ubuntu 24.04 on WSL2](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723530789) |
| --- | --- | --- |
| GitHub runner | `ubuntu-22.04` | `windows-2025`, Windows Server 2025 |
| Linux kernel | `6.8.0-1077-azure` | `6.18.58.1-microsoft-standard-WSL2` |
| GCC | 11.4.0 | 13.3.0 |
| Python | 3.10.12 | 3.12.3 |
| Install and build | 103 s | 242 s |
| Full S1 stage | 36 s | 123 s |
| Entire job | 161 s | 468 s |

Times are rounded to seconds from this run only. The complete job includes OS package setup and, on Windows, distribution import. The full S1 stage starts at `Fresh S1 simulations and comparison` and ends at the second nine-table pass. Both platforms used SUMO 1.22.0, OMNeT++ 6.1.0 core and Veins 5.3.1.

The Windows job used WSL package 3.0.5.0 and imported a new Canonical Ubuntu 24.04 filesystem with `--version 2`. The job checked the guest version and Linux kernel, then ran as user `rtbs` in `/home/rtbs`. The [workflow](../.github/workflows/rtbs-platforms.yml) pins the image SHA-256 to `2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934`. If Canonical replaces the image at `current/`, the job stops before import. Check the [published hashes](https://cloud-images.ubuntu.com/wsl/releases/24.04/current/SHA256SUMS) for `ubuntu-noble-wsl-amd64-24.04lts.rootfs.tar.gz` and review the new image before updating the pin.

## Checks completed on each platform

- 12 demo tests, 6 metric tests and 3 scene tests passed. The scene tests ran before both the smoke test and the full experiment.
- Archived S1 events reproduced 9/9 CSVs. The smoke test reproduced all 12 OFF/ON pairs for seed 101 in 24 simulations.
- With fixed demo delays, the C++ compatibility check matched all 180 pairs across 16 numerical fields per pair.
- The full stage used 30 SUMO trajectories, seeds 101–130. Six conditions × two policies × two signal states produced 720 main simulations. Six additional outage timings produced 720 more. The original outage timing was reused from the main stage.
- All 1,440 simulations per platform were separate from the smoke and demo checks. The comparison covers published tables. Runtime metadata, machine paths and raw simulator logs can differ.

## Output verification

The two jobs printed the following SHA-256 values for their freshly generated files. Each matched the corresponding entry in the [reference manifest](../experiments/sumo-omnetpp/SHA256SUMS). Row counts exclude headers.

| S1 output | Rows | SHA-256 on both platforms |
| --- | ---: | --- |
| [contrasts.csv](../experiments/sumo-omnetpp/results/contrasts.csv) | 180 | `8737c5c40c13bcb176432217b29dbd88d8061c08866fb88b0acb980d798947a9` |
| [freshness-summary.csv](../experiments/sumo-omnetpp/results/freshness-summary.csv) | 36 | `827e6443cc5caedd3b6cad78e41be4572b832b8513cc6dd1bf0733b4d5664e0a` |
| [freshness.csv](../experiments/sumo-omnetpp/results/freshness.csv) | 1080 | `eeee8af5db4e70333fe3745f1a8c5a4620cce75d325505ff8daa91464cbde4da` |
| [paired-bootstrap.csv](../experiments/sumo-omnetpp/results/paired-bootstrap.csv) | 7 | `077c6cb3806ed5bc41d1c210a29ea6a77e21c8946dadfe8e63a31e0b9eaf5b02` |
| [pairs.csv](../experiments/sumo-omnetpp/results/pairs.csv) | 360 | `c97913d29ca0f7f9a6210a97ba72dee1ee5f9af0a4eda482217f81bc429c881e` |
| [phase-summary.csv](../experiments/sumo-omnetpp/results/phase-summary.csv) | 14 | `b0b69504bd76041c5c07b61c1097ff453e2090d57d194f15329adfb505da6360` |
| [phase.csv](../experiments/sumo-omnetpp/results/phase.csv) | 420 | `33df678afd123eecf6b8a3c3510e6b7ac00179c28823782f992d03b85cb094bd` |
| [sensitivity.csv](../experiments/sumo-omnetpp/results/sensitivity.csv) | 240 | `78e91fafef863b496fc7a2348e74b9f649a7e8b1166ade3af1df82d8df2194a3` |
| [summary.csv](../experiments/sumo-omnetpp/results/summary.csv) | 48 | `6bed4c0a571c0357aff20328455702cd933bf5dd22d6428a9406fe8f153bed2e` |

The reference results, demo files, event archive and model are unchanged from [the original S1 release](https://github.com/tuanminhpham/right-to-be-seen/tree/428d9f2afba525abec86b911ebe5175389c6221b). An extra installation check in isolated Linux user namespaces exposed a `tar` ownership error for unmapped UIDs. The installer now extracts archives with `--no-same-owner`. Both hosted jobs used this correction.
