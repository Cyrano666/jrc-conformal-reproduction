# Reproduction guide

Use the [numerical archive v1.0.0](https://github.com/Cyrano666/jrc-conformal-reproduction/releases/tag/v1.0.0) with the main branch to reproduce the manuscript figure labels. The [v1.0.0 source](https://github.com/Cyrano666/jrc-conformal-reproduction/tree/v1.0.0) produces the same numerical results with the earlier axis and legend text. Run commands from the repository root in Python 3.12, with assertions enabled. Keep the original directory names because the scripts resolve files relative to them.

## Choose the check

1. **Check the reported summaries.** Run `python audits/check_results.py` with the standard library. This checks both protocol locks, the eight headline comparisons, the class omissions and joint calibration results, the four confidence settings and the secondary HHAR results. It reads the tracked CSVs.
2. **Replay from stored scores.** Install the dependencies and numerical files below. This stage needs no GPU. The first run may take longer while Numba compiles functions.
3. **Fit new classifiers.** Follow the [refitting instructions](REFITTING.md) in a separate checkout with the original datasets. The public replay files do not include source row indices or semantic class IDs.

## Install and test

```sh
python -m pip install -r requirements.txt
python get_artifacts.py
python boundary_demo.py --pool-size 240
python reproduce.py --smoke
python confirmation_hhar/reproduce.py --smoke
```

The installer verifies the byte count and SHA-256 in [artifacts.json](../artifacts.json), then checks all 2,540 entries against the embedded manifest. If automatic download is unavailable, download `frozen_artifacts.zip` from the release and run `python get_artifacts.py --archive /path/to/frozen_artifacts.zip`. Use a clean checkout if the installer reports a conflict. Do not merge a previous archive into the working copy.

At pool size 240 the crossing probability is approximately 0.046059681. The two smoke tests replay one model fit per study and compare with recorded evaluations.

## Recreate the two post hoc analyses

```sh
python audits/class_omissions.py
python audits/mechanism.py
```

**Table 5.** For each policy, the first command checks 16,800 records from 105 USC-HAD fits, four pool ceilings and 40 draws. The last two ceilings give the same 480-window pool and retain their original weights. A loss occurs when full calibration retained the true class and the returned set omitted it. We average the fraction of affected windows within each run, then average the fractions across runs. The output includes both the number of affected runs and the mean loss per 1,000 windows.

**Table 7.** The second command replays all 16,800 USC-HAD records and 1,800 HHAR records for three rules. They use the same order, checks, stopping rule and output threshold. The script compares the two original methods to the archived campaigns and verifies all six results against [mechanism.csv](../audits/mechanism.csv). The difference between JRC and the sum of actual tails is 2.87 percentage points on USC-HAD and 2.46 on HHAR before rounding the table entries.

## Full replay and plots

```sh
python reproduce.py
python confirmation_hhar/reproduce.py
python revision7/prior_audit.py --full
python visualization/rebuild_figures.py
```

The first two commands create timestamped output directories for 354 and 45 fits. The prior analysis and figure scripts write named outputs, so run them in a working copy. Figures 2–7 use recorded numerical results. Figure 1 is an explanatory diagram. In Figure 5, the horizontal axis measures the mean number of extra classes allowed per window. The vertical axis measures the percentage of calibration labels saved. In Figure 6, the uniform-prior confidence sequence is the prior/posterior-ratio procedure with a uniform prior. The markers show stopping times. The rest of each curve is a retrospective replay.

## Paper to file map

| Paper | Files relative to the root |
|---|---|
| Tables 1–2 | [Method](METHOD.md), [data sources](DATA.md), study protocols and preprocessing scripts |
| Tables 3–4 and 8 | `revision6/summaries/overview.csv`, `failure_rates.csv`, and installed `campaign_cells.csv` in the same directory |
| Table 5 | `audits/class_omissions.py` and `audits/class_omissions.csv` |
| Table 6 | `revision6/summaries/model_summary.csv` and original classification metrics in the installed USC-HAD fit metadata |
| Table 7 | `audits/mechanism.py` and `audits/mechanism.csv` |
| Table 9 | `revision7/prior_full_summary.csv` |
| Table 10 | `revision6/runtime.csv` and `boundary_demo.py` |
| Table 11 and Section 5.8 | `confirmation_hhar/summaries/overview.csv`, `failure_rates.csv` and `paired_intervals.csv` |
| Section 5.6 | `revision6/sensitivity.csv` with mode `whole` and installed `revision6/schema_sensitivity/overview.csv` |
| Section 6.3 | `revision6/sensitivity.csv` with mode `even_to_odd` |

The additional 105 sensitivity cases use the exclusion protocol. They do not increase the number of main fits. The public archive stores ranks for calibration replay, so class-specific metrics such as macro-F1 come from the original model fits. For the conversion method see [build_rank_archive.py](../audits/build_rank_archive.py). This provenance script requires the original unconverted records and is unnecessary for public replay. See [data sources](DATA.md) for the information retained in the rank representation.
