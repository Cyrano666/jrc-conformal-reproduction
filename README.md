# Joint Rank Calibration

Reproduction materials for **Sequential calibration for preserving conformal prediction sets with fewer labels**, by Xin Feng, Chengsi Tang and Decong Yang.

How many calibration labels do we need before we can keep every class that full calibration would offer? Joint Rank Calibration (JRC) bounds the full threshold at scheduled checks. It stops when the mean number of classes that could be added on a prespecified batch falls within the review budget. The joint guarantee is conditional on a fixed pool and classifier, with queries drawn uniformly without replacement.

## Verify the paper

Use Python 3.12. The first check needs only the standard library. It compares the tracked summaries with the paper and verifies the protocol hashes.

```sh
git clone --depth 1 https://github.com/Cyrano666/jrc-conformal-reproduction.git
cd jrc-conformal-reproduction
python audits/check_results.py
```

For a replay from the model outputs, use a fresh Python environment. The installer downloads the [versioned archive](https://github.com/Cyrano666/jrc-conformal-reproduction/releases/tag/v1.0.0) and checks both the archive and every file in it.

```sh
python -m pip install -r requirements.txt
python get_artifacts.py
python boundary_demo.py --pool-size 240
python reproduce.py --smoke
python confirmation_hhar/reproduce.py --smoke
python audits/class_omissions.py
python audits/mechanism.py
```

The two smoke tests replay one fit from each study. The last two commands check all relevant records for Tables 5 and 7. See the [full reproduction guide](docs/REPRODUCTION.md) for the 354 fits in the seven-dataset study and 45 HHAR fits, the figure scripts and the table-to-file map.

## Main results

The table gives the percentage of calibration labels saved with LAC, 95% confidence and a budget of 0.5 extra classes per input on average. Each row compares methods on the same pools and query orders.

| Dataset | Bonferroni HG | Sum of actual tails | JRC |
|---|---:|---:|---:|
| USC-HAD | 17.91% | 20.80% | 23.67% |
| HHAR | 28.58% | 31.56% | 34.03% |

The [rank-bound analysis](audits/mechanism.csv) separates the effects of rank discreteness and repeated crossings. The [class omission analysis](audits/class_omissions.csv) compares the choices retained on USC-HAD. Per 1,000 windows, a fixed 75% sample lost 4.27 correct choices offered by full calibration. JRC lost 0.28. Both analyses are post hoc.

## What the archive contains

The [release](https://github.com/Cyrano666/jrc-conformal-reproduction/releases/tag/v1.0.0) includes ranked probabilities, the true class rank per window, benchmark group codes, evaluation records and summaries. The rank representation preserves all LAC and APS scores needed for acquisition replay. It omits raw signals, activity labels, original row indices and training examples. Point-classifier macro-F1 comes from the recorded fits.

- [Study design and guarantees](docs/METHOD.md)
- [Data sources, attribution and interpretation](docs/DATA.md)
- [Refitting from provider data](docs/REFITTING.md)
- [HHAR study](confirmation_hhar/README.md)
- [Archive citation](CITATION.cff)

The numbered directories preserve the paths used by the study scripts. The main branch uses the v1.0.0 numerical archive. It updates figure labels while preserving the v1.0.0 calculations.
