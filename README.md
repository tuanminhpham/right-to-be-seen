# The Right to Be Seen

**Open benchmarking for equitable cooperative perception**

A passenger steps out from behind a stopped bus. A roadside sensor has a clear view, but the approaching vehicle does not. How soon would the vehicle receive information about the passenger if the passenger sent no personal location signal? What happens if the roadside processor is busy?

This project aims to give people who share a street a way to ask such questions, define repeatable tests and inspect the results. The current release is an **exploratory timing demo** with synthetic inputs.

[Download the standalone HTML](https://github.com/tuanminhpham/right-to-be-seen/raw/refs/heads/main/demo/index.html) · [Demo guide](demo/README.md) · [Results](demo/data/edge-summary.csv) · [Method and limitations](docs/methodology.md)

## Try one comparison

Open [demo/index.html](demo/index.html) locally in a browser with JavaScript enabled. On GitHub, use **Download raw file** to save the HTML first. The file works offline without a server, an account or location access. Select **English** to switch from Vietnamese.

1. Choose **Busy edge processor** and a **1500 ms** lead target. Inspect the rows with the personal signal off.
2. Cyclic scheduling misses the target in **4 of 18** examples. Longest waiting first misses it in **0 of 18**.
3. Change the target to **1800 ms**. Both policies now miss **6 of 18**. Use the detail table to inspect the individual tracks.

The example shows why the choice of target matters. The targets are illustrative. The 18 pairs come from three scripted tracks in six starting orders and are statistically dependent.

## What the demo measures

Each pair keeps the onboard and roadside observations fixed and toggles one additional signal from the road user. The demo measures how early information arrives relative to a scripted crossing. The first valid arrival wins, so an extra signal can only help or leave the result unchanged in this model.

The example and its code were generated with AI assistance. There are no field observations, real vehicle interfaces or participant records. These results cannot establish detection accuracy, crash risk or the safety of any deployed vehicle.

## Reproduce the results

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
| [docs/](docs/) | Methods, assumptions and proposed extensions |

The top-level `src/`, `scenarios/`, `benchmarks/`, `datasets/`, `experiments/` and `tests/` directories are reserved for future work. All working code and tests for this version live under `demo/`.

## Suggest a scenario

What road situation should be tested next? [Open an issue](https://github.com/tuanminhpham/right-to-be-seen/issues/new) in English or Vietnamese. Describe the obstruction, who might be missed, which two conditions to compare and what decision the result would inform. A fictional example is enough. Please omit identifying details, precise locations, faces, registration plates and travel histories.

## License and citation

The code and demo are available under the [Mozilla Public License 2.0](LICENSE). See [CITATION.cff](CITATION.cff) for citation metadata. Include the commit you tested when reporting a result.
