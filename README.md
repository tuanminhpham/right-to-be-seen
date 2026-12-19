# The Right to Be Seen

**Open benchmarking for equitable cooperative perception**

A passenger steps out from behind a stopped bus. A roadside sensor has a clear view, but the approaching vehicle does not. How soon would the vehicle receive information about the passenger if the passenger sent no personal location signal? What happens if the roadside processor is busy?

Choose the [bilingual timing demo](demo/README.md) to explore a scripted example in a browser or the [SUMO–OMNeT++ pilot](experiments/sumo-omnetpp/) to reproduce the bus-stop experiment with simulated radio traffic. Both use synthetic data. The interactive page continues to show the original demo.

[English installation guide](experiments/sumo-omnetpp/README.md) · [Hướng dẫn cài đặt và tái lập bằng tiếng Việt](experiments/sumo-omnetpp/README.vi.md) · [Báo cáo thiết kế PDF](docs/RTBS-SUMO-OMNeT-Design-VI.pdf)

## Reproduce the bus-stop experiment

Clean builds on [Ubuntu 22.04](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723531050) and [Ubuntu 24.04 under WSL2](https://github.com/tuanminhpham/right-to-be-seen/actions/runs/50468370179/job/155723530789) each reproduced 9/9 S1 tables byte for byte. [Verification record and file hashes](docs/s1-verification.md) · [Run both jobs on GitHub](https://github.com/tuanminhpham/right-to-be-seen/actions/workflows/rtbs-platforms.yml)

**From a fresh checkout** on Ubuntu 22.04 or WSL2 Ubuntu 24.04, first [install the Ubuntu packages](experiments/sumo-omnetpp/README.md#install-the-simulators-and-run-from-source). Then run this command from the repository root. It rebuilds the original demo in a temporary folder, checks the archived events, installs the simulators and regenerates all nine S1 tables.

```bash
bash experiments/sumo-omnetpp/scripts/reproduce-all.sh
```

**For an offline check** of the nine tables using the archived events, run `python3 -B experiments/sumo-omnetpp/tools/reproduce.py` from the repository root. This needs only Python and its standard library. Both paths report `PASS 9/9 tables match byte for byte.` The complete run reports it twice, once for the archive and once for the new simulations.

The full run replays 30 SUMO traces through OMNeT++ and Veins. It runs 720 main configurations and 720 additional configurations that vary the timing of a roadside outage. Every comparison keeps the vehicle and pedestrian trajectories fixed.

**Why measure freshness?** With a busy edge worker and the personal signal off, both policies delivered the first report on time in all 30 scenes. At 1500 ms before lane entry, 14 scenes under cyclic scheduling and 21 under longest waiting first lacked a report sampled within the last 500 ms. These exploratory thresholds are illustrative. The policy ranking on first arrivals also changes with the timing of the outage.

[Lead times](experiments/sumo-omnetpp/results/summary.csv) · [Freshness at the decision time](experiments/sumo-omnetpp/results/freshness-summary.csv) · [Outage timing](experiments/sumo-omnetpp/results/phase-summary.csv)

## Try the interactive timing demo

[Download the standalone HTML](https://github.com/tuanminhpham/right-to-be-seen/raw/refs/heads/main/demo/index.html) · [Demo guide](demo/README.md) · [Demo results](demo/data/edge-summary.csv) · [Method and limitations](docs/methodology.md)

Open [demo/index.html](demo/index.html) locally in a browser with JavaScript enabled. On GitHub, use **Download raw file** to save the HTML first. The file works offline without a server, an account or location access. Select **English** to switch from Vietnamese.

1. Choose **Busy edge processor** and a **1500 ms** lead target. Inspect the rows with the personal signal off.
2. Cyclic scheduling misses the target in **4 of 18** examples. Longest waiting first misses it in **0 of 18**.
3. Change the target to **1800 ms**. Both policies now miss **6 of 18**. Use the detail table to inspect the individual tracks.

The example shows why the choice of target matters. The targets are illustrative. The 18 pairs come from three scripted tracks in six starting orders and are statistically dependent.

## What the demo measures

Each pair keeps the onboard and roadside observations fixed and toggles one additional signal from the road user. The demo measures how early information arrives relative to a scripted crossing. The first valid arrival wins, so an extra signal can only help or leave the result unchanged in this model.

The demo and the simulation pilot were developed with AI assistance. There are no field observations, real vehicle interfaces or participant records. These results cannot establish detection accuracy, crash risk or the safety of any deployed vehicle.

## Reproduce the scripted demo

Use Python 3.9 or later. The demo uses only the Python standard library. Run the following from the repository root. On Windows, substitute `py -3` for `python3` if needed.

```sh
python3 -B -m demo.src.replay
python3 -B -m demo.src.edge_replay
python3 -B -m demo.src.build_card
python3 -B -m unittest discover -v
```

The first three commands rebuild four CSV files and the HTML page. The last runs 12 automated checks. To check the committed outputs without rebuilding, run only the last command.

## Repository guide

| Path | Contents |
| --- | --- |
| [demo/](demo/) | Bilingual offline demo, reproduction instructions and example results |
| [demo/src/](demo/src/) | Two timing models, HTML generator and template |
| [demo/data/](demo/data/) | Synthetic paired observations and summaries |
| [demo/tests/](demo/tests/) | Regression tests for the models, tables and page |
| [experiments/sumo-omnetpp/](experiments/sumo-omnetpp/) | S1 simulator, setup scripts, synthetic event logs and nine reference tables |
| [docs/](docs/) | Demo methodology and pilot design report |

The 12 tests in `demo/tests/` check the scripted example. The pilot has separate checks for scene geometry, timing metrics, demo compatibility and full simulation output.

## Suggest a scenario

What road situation should be tested next? [Open an issue](https://github.com/tuanminhpham/right-to-be-seen/issues/new) in English or Vietnamese. Describe the obstruction, who might be missed, which two conditions to compare and what decision the result would inform. A fictional example is enough. Please omit identifying details, precise locations, faces, registration plates and travel histories.

## License and citation

The project source is available under the [Mozilla Public License 2.0](LICENSE). See [CITATION.cff](CITATION.cff) for citation metadata. Include the commit you tested when reporting a result.
