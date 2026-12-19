# S1 · A pedestrian emerging from behind a stopped bus

[Hướng dẫn tiếng Việt](README.vi.md) · [Design report in Vietnamese](../../docs/RTBS-SUMO-OMNeT-Design-VI.pdf) · [Main results](results/summary.csv) · [Timing sensitivity](results/phase-summary.csv) · [Freshness](results/freshness-summary.csv)

How early does a vehicle learn about a pedestrian who sends no location signal? Does the vehicle still have a recent observation when it needs one? This pilot replays SUMO trajectories through an OMNeT++ and Veins model of an IEEE 802.11p channel. It pairs the same pedestrian, vehicle, movement and roadside workload with the personal signal off and on.

## Reproduce the nine published tables

To generate fresh events, [skip to the full installation](#install-the-simulators-and-run-from-source). This shorter check uses the Python standard library, including `lzma`. It works offline after cloning. Use `py -3` on Windows if needed.

```sh
git clone https://github.com/tuanminhpham/right-to-be-seen.git
cd right-to-be-seen/experiments/sumo-omnetpp
python3 -B tools/reproduce.py
```

The script extracts [the application logs](results/event-logs.tar.xz) into a temporary directory, checks the 30 input blocks, validates the early control and paired service budgets, and compares all nine generated CSVs byte for byte. Expect `PASS 9/9 tables match byte for byte.` This checks the analysis using recorded events. To generate the events from scratch, follow the next section.

For six metric tests and the log comparison together, run `bash scripts/run.sh verify`. On Linux, `sha256sum -c SHA256SUMS` checks the tracked experiment files.

## Install the simulators and run from source

Use a fresh **Linux x86-64** checkout with Bash and internet access. The headless stack uses SUMO 1.22.0, OMNeT++ 6.1.0 core and Veins 5.3.1. The original reference build used Debian 13 with GCC 14.2 and Python 3.12.16.

**Verified on 19 December 2026.** Both [Ubuntu 22.04](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723531050) and [WSL2 Ubuntu 24.04](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723530789) reproduced all 1,440 S1 runs and matched all nine published tables. See the [verification record](../../docs/s1-verification.md) for the two toolchains, job timings and checksums.

### 1. Open Ubuntu

**Ubuntu 22.04** users can go straight to step 2. **Windows with WSL2** users should first check their distributions in PowerShell.

```powershell
wsl.exe --list --verbose
```

If Ubuntu 24.04 is missing, run `wsl.exe --install -d Ubuntu-24.04` in an administrator PowerShell. Restart if prompted and complete first launch. Check that the `VERSION` column reads `2`. If it reads `1`, [back up the distribution before converting it](https://learn.microsoft.com/en-us/windows/wsl/basic-commands#set-wsl-version-to-1-or-2) with `wsl.exe --set-version Ubuntu-24.04 2`. Substitute the name shown in your list if it differs.

```powershell
wsl.exe -d Ubuntu-24.04
```

Run all remaining commands in **Ubuntu Bash**. Check `cat /etc/os-release` and `uname -r`. The WSL2 job requires Ubuntu 24.04 and a kernel name containing `microsoft-standard-WSL2`. Keep the checkout in your Linux home directory, away from `/mnt/c` and paths containing spaces.

### 2. Install operating system packages

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    build-essential pkg-config bison flex m4 perl curl ca-certificates git \
    python3 python3-venv libgl1 libx11-6 libxext6 libxrender1 zlib1g
```

### 3. Rebuild the demo and run the entire experiment

Start in a new shell without another OMNeT++ environment loaded. Only the package installation above uses `sudo`. Each invocation of `mktemp` creates a new directory under your home, preserving previous checkouts and results.

```bash
cd ~
src=$(mktemp -d "$HOME/rtbs.XXXXXXXX")
git clone https://github.com/tuanminhpham/right-to-be-seen.git "$src" && cd "$src"
git rev-parse HEAD
bash experiments/sumo-omnetpp/scripts/reproduce-all.sh
```

To run the exact tested revision, insert `git switch --detach 80ed53d7e7b6b3b3833adb9ba4907e3a9e7fc2d1` immediately after cloning and entering the directory.

The [complete script](scripts/reproduce-all.sh) uses the checkout’s own `.local/` under `experiments/sumo-omnetpp/`. It ignores `RTBS_PREFIX` and `RTBS_USE_SYSTEM`. The [installer](scripts/install.sh) verifies SHA-256 digests of the two source archives, installs `eclipse-sumo==1.22.0` in a Python virtual environment and builds the libraries and model. The headless build needs no GUI, INET, Simu5G or TraCI server. See the separate licences of [OMNeT++](https://github.com/omnetpp/omnetpp/releases/tag/omnetpp-6.1.0), [Veins](https://veins.car2x.org/download/) and [SUMO](https://eclipse.dev/sumo/).

| Stage | Expected result |
| --- | --- |
| Original demo | 12 tests pass. Four CSVs and `index.html` rebuilt in a temporary folder match the originals byte for byte. |
| `verify` | Six metric tests pass and all nine tables match when recomputed from archived events. |
| `smoke` | Three scene tests pass. Seed 101 gives 24 simulations and 12 matching OFF/ON pairs. |
| `demo` | All 180 pairs match on 16 numerical fields each using the [original demo’s fixed delays](../../demo/data/edge.csv) and C++ submission events. |
| `full` | Regenerate 30 SUMO traces, seeds 101–130. Run 720 main cases and 720 outage variants, then compare all nine tables byte for byte. |

Look for **two** occurrences of `PASS 9/9 tables match byte for byte.` The first checks the archived logs. The second must follow `Fresh S1 simulations and comparison` and be followed by `Results: .../runs/full.XXXXXXXX`. Keep that directory, including `versions.txt` and the generated CSVs. The published files in `results/` stay unchanged.

### Run stages separately

To diagnose a failure or rerun just one stage, use the following commands from the repository root. These cover S1 alone. After installation, `bash scripts/run.sh full` from the experiment directory produces a fresh run without rebuilding the simulator stack.

```bash
cd experiments/sumo-omnetpp
sha256sum -c SHA256SUMS
bash scripts/run.sh verify
bash scripts/install.sh
bash scripts/run.sh smoke
bash scripts/run.sh demo
bash scripts/run.sh full
```

### Check a completed run

From `experiments/sumo-omnetpp`, substitute the path printed after `Results`. Expect nine matches and **60** success lines, one per log. Each of 30 seeds has a main and an outage log with 24 successful simulations each.

```bash
run_dir=runs/full.XXXXXXXX
python3 -B tools/reproduce.py --compare "$run_dir"
grep -hFx 'Run statistics: total 24, successful 24' "$run_dir"/{101..130}/{simulation,extra}.log | wc -l
cat "$run_dir/versions.txt"
```

To run on fresh hosted machines, open [GitHub Actions](https://github.com/tuanminhpham/right-to-be-seen/actions/workflows/rtbs-platforms.yml), choose **Run workflow**, select `main` and start the run. Each [job](../../.github/workflows/rtbs-platforms.yml) checks the operating system and commit before starting. The Windows job imports a clean Ubuntu image under WSL2 and runs the experiment as an unprivileged user. Both jobs print the software versions and nine output digests.

### Alternatives and troubleshooting

- If `tar` reports `Cannot change ownership` inside a user namespace, use the updated installer. It extracts the archives with `--no-same-owner` so the files belong to the installing user.
- When troubleshooting individual stages, use `bash scripts/install.sh` and `bash scripts/run.sh` from `experiments/sumo-omnetpp`. The complete script always chooses the local stack.
- Reduce build parallelism with `JOBS=2 bash scripts/install.sh`. Set `WORKERS=1 bash scripts/run.sh full` to process one main block at a time. The default is three.
- To keep the dependencies elsewhere, `export RTBS_PREFIX="$HOME/rtbs-stack"` before installation and in subsequent shells. If all three simulators are already available, source your OMNeT++ `setenv`, set `VEINS_HOME` to the built Veins tree, check `sumo --version` and run `RTBS_USE_SYSTEM=1 bash scripts/run.sh smoke`.
- An optional IDE Python module warning during the headless build can occur. Look for the final message `Built the S1 experiment.` If the build fails, inspect the first compiler error. A missing `libGL.so.1` usually means the SUMO wheel needs the runtime packages listed above.
- If the comparison reports `DIFF`, inspect the named CSV and line, then compare `versions.txt`, `<seed>/scene.json`, `simulation.log` and `extra.log`. Platform and compiler differences can change floating-point timings. Keep the original references intact.
- Use `python3 -B tools/reproduce.py --compare runs/full.X` with the actual folder name to compare its tables. To recompute the tables from its recorded logs, run the following in Bash.

```sh
run_dir=runs/full.X  # replace with the printed path
python3 -B tools/analyze.py "$run_dir"
python3 -B tools/phase.py "$run_dir" --reuse
python3 -B tools/paired.py "$run_dir"
python3 -B tools/freshness.py "$run_dir"
python3 -B tools/reproduce.py --compare "$run_dir"
```

## What is simulated

1. [SUMO](sumo/generate.py) generates positions at 50 ms intervals. A pedestrian enters a fixed strip of the approaching vehicle's lane at time T. A second pedestrian and a bicycle compete for roadside processing. Only the crossing pedestrian is scored. The crossing and road overlap geometrically, with no yielding or braking feedback.
2. [The application](omnet/Experiment.cc) replays the last five seconds before T. A planar visibility model samples every 100 ms. The vehicle has a 40 m forward range and the roadside sensor has an 8 m observation region. The bus obstructs the optical path. These ranges do not set the radio range.
3. The roadside processor selects at most one observation per slot. `cycle` rotates through visible objects. `oldest` prioritises unserved objects, then the longest time since selection, breaking ties cyclically. A FIFO worker takes 100 ms per available service slot. Neither rule sees the beacon state or delivery feedback.
4. A roadside report uses 300 bytes. A hypothetical personal V2X device can transmit 200 bytes after 50 ms of processing. Both use the same [802.11p channel](omnet/omnetpp.ini) at 6 Mbit/s and 20 mW. The receiver also has local observations after 50 ms. The packet contents use simplified metadata and assume correct object association.
5. OFF silences the target device. ON enables it within the roadside region. MASKED re-scores ON receptions while ignoring personal reports at the receiver. This separates the information gain from the effect of extra traffic under the open-loop receiver model.

| Condition | Change relative to reference |
| --- | --- |
| `reference` | All service opportunities available, no imposed outage or background senders. |
| `edge_busy` | Six unavailable service slots starting at −2200 ms and spaced 200 ms apart. |
| `link_loss` | Suppress completed roadside reports before MAC submission in [−2300, −1600) ms. This is an imposed outage at the roadside output. |
| `both` | Combine the previous two changes. |
| `early_control` | Move both disturbances before the first observation. Application logs must match reference. |
| `congested` | Eight background radios each send 1000 bytes every 20 ms with seeded phases. |

For seed i the initial order uses 70000+i, background phases use 80000+i, and OMNeT++ uses 90000+i with separate per-node random streams. The two policies share the same inputs. Packet-level draws can diverge as channel activity changes.

## How to interpret the results

Let s be the sample time and r the time it becomes usable at the receiver. The first report satisfying `s ≤ r < T` and `r − s ≤ 500 ms` determines the lead `L = T − r`. With no such report, record zero and a separate no-valid flag. A lead equal to the target meets it. The additional freshness endpoint asks whether any report satisfies `D − 500 ms ≤ s ≤ r ≤ D` at `D = T − 1500 ms`.

| OFF outcome across the same 30 traces | Cyclic | Longest waiting first |
| --- | ---: | ---: |
| Late first report, busy edge | 0 | 0 |
| No fresh report at D, busy edge | 14 | 21 |
| Late first report, roadside outage starting at −2300 ms | 8 | 13 |
| Late first report, same 700 ms outage starting at −2200 ms | 10 | 5 |

The apparent ranking changes when the outage moves by one slot. The equal-weight average over seven starts gives a cyclic minus oldest miss-rate difference of −0.95 percentage points, with an exploratory 95% bootstrap interval from −5.24 to +3.33. The sweep and freshness endpoint were added after seeing initial results. Bootstrap sampling keeps all variants of each independent mobility seed together. The 1,440 runs represent 30 synthetic traces.

| Output | Interpretation |
| --- | --- |
| [pairs.csv](results/pairs.csv) | 360 pairs. Lead gap is ON minus OFF. Information contribution is ON minus MASKED. Load contribution is MASKED minus OFF. CBR is a fraction over 5 s. |
| [summary.csv](results/summary.csv) | Four targets, 1000, 1500, 1800 and 2000 ms. Filter by policy and condition. |
| [contrasts.csv](results/contrasts.csv) | Per-seed comparisons of signal, impairment and policy effects. |
| [sensitivity.csv](results/sensitivity.csv) | Alternative maximum ages, a clear local view and a 75 m local range. |
| [phase.csv](results/phase.csv) and [phase-summary.csv](results/phase-summary.csv) | Seven starts of the roadside outage. The original start reuses the main run. |
| [freshness.csv](results/freshness.csv) and [freshness-summary.csv](results/freshness-summary.csv) | A value of one indicates no fresh report at D. |
| [paired-bootstrap.csv](results/paired-bootstrap.csv) | Exploratory percentile intervals over 10,000 resamples of whole seed blocks. |

The archive contains one directory per seed. Each filename ends with the radio index for the vehicle (0), roadside unit (1) or target (2). In the event rows, object 0 is the crossing pedestrian, 1 the bicycle and 2 the other pedestrian. Times are relative to T. The final `cbr` row stores the node index in `obj` and the channel busy fraction in `event_ms`. The simulation logs another 50 ms after T. Arrivals at or after T never qualify for the lead metric.

This AI-assisted pilot uses synthetic movement, idealised sensing and a simplified receiver. It measures message timing. It cannot establish camera accuracy, real-world inequity, stopping performance or crash risk. The thresholds and radio assumptions are experimental choices. The [interactive demo](../../demo/) still displays its original scripted data.
