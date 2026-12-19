# S1 · A pedestrian emerging from behind a stopped bus

[Hướng dẫn tiếng Việt](README.vi.md) · [Design report in Vietnamese](../../docs/RTBS-SUMO-OMNeT-Design-VI.pdf) · [Main results](results/summary.csv) · [Timing sensitivity](results/phase-summary.csv) · [Freshness](results/freshness-summary.csv)

How early does a vehicle learn about a pedestrian who sends no location signal? Does the vehicle still have a recent observation when it needs one? This pilot replays SUMO trajectories through an OMNeT++ and Veins model of an IEEE 802.11p channel. It pairs the same pedestrian, vehicle, movement and roadside workload with the personal signal off and on.

## Reproduce the nine published tables

This path uses the Python standard library, including `lzma`. It works offline after cloning. We tested Python 3.12.16. Use `py -3` on Windows if needed.

```sh
git clone https://github.com/tuanminhpham/right-to-be-seen.git
cd right-to-be-seen/experiments/sumo-omnetpp
python3 -B tools/reproduce.py
```

The script extracts [the application logs](results/event-logs.tar.xz) into a temporary directory, checks the 30 input blocks, validates the early control and paired service budgets, and compares all nine generated CSVs byte for byte. Expect `PASS 9/9 tables match byte for byte.` This checks the analysis using recorded events. To generate the events from scratch, follow the next section.

For six metric tests and the log comparison together, run `bash scripts/run.sh verify`. On Linux, `sha256sum -c SHA256SUMS` checks the tracked experiment files.

## Install the simulators and run from source

The installer targets **Linux x86-64 and Bash**. For Windows use Ubuntu in WSL2. Keep the checkout under your Linux home directory in a path without spaces. The headless reference build used Debian 13, GCC 14.2, Python 3.12.16, SUMO 1.22.0, OMNeT++ 6.1.0 core and Veins 5.3.1. The following package names are for Ubuntu 22.04/24.04. Run the commands from `experiments/sumo-omnetpp` after cloning. Install Git first if missing.

```sh
sudo apt-get update
sudo apt-get install -y build-essential pkg-config bison flex m4 perl curl ca-certificates git \
    python3 python3-venv libgl1 libx11-6 libxext6 libxrender1 zlib1g
bash scripts/install.sh
bash scripts/run.sh smoke
bash scripts/run.sh full
```

The [installer](scripts/install.sh) downloads and verifies two pinned source archives, installs `eclipse-sumo==1.22.0` in a virtual environment and builds OMNeT++, Veins and the experiment under your account. The local dependency directory is `.local/`. No GUI, INET, Simu5G or TraCI server is needed. The simulator distributions have their own licences. See [OMNeT++](https://github.com/omnetpp/omnetpp/releases/tag/omnetpp-6.1.0), [Veins](https://veins.car2x.org/download/) and [SUMO](https://eclipse.dev/sumo/).

| Command after installation | What a successful run checks |
| --- | --- |
| `bash scripts/run.sh smoke` | Three scene tests, then 24 runs for seed 101. All 12 OFF/ON pairs match the corresponding reference rows. |
| `bash scripts/run.sh full` | Seeds 101–130, 720 main runs and 720 additional runs for the outage sweep. Rebuilds all nine tables in a new directory and checks exact equality. |
| `bash scripts/run.sh demo` | Optional regression against [the original demo](../../demo/data/edge.csv). Compares 16 numerical fields for each of 180 pairs using the demo's fixed delays and C++ submission events. |

Each smoke or full run creates a new directory under `runs/`. The last line prints its path. Keep `versions.txt` with the outputs. The experiment never replaces the published tables in `results/`. A successful full run ends with `PASS 9/9 tables match byte for byte.` Report the tested commit with `git rev-parse HEAD`.

### Alternatives and troubleshooting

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
