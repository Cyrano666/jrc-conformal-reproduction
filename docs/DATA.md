# Data sources and numerical records

The [replay archive](../README.md) supports the calibration experiments in *Sequential calibration for preserving conformal prediction sets with fewer labels*. To fit the classifiers yourself, obtain the original recordings from the providers below and follow the [refitting guide](REFITTING.md).

## What a replay record contains

For each calibration or test window, the archive stores the predicted probabilities in descending order and the position of the true class in that ordering. Equal probabilities follow the original class order. Positions refer to a single window. A given position can represent different activities on different windows.

This representation preserves both scores used in the paper. At each position, the LAC score equals one minus the probability there. The APS score is the cumulative probability up to and including that position. The true class position selects its exact score under either rule. This is enough to replay calibration, compare nested sets on the same window and count omissions of the correct class. Recovering the names of omitted activities would require the original class mapping.

The archive retains benchmark participant IDs for sampling, pairing and participant-level summaries. It also includes scores and summaries by group and query run. It omits the original activity labels, source row indices, training examples, raw sensor streams and the USC-HAD README.

## UCI Machine Learning Repository

The seven source records below list [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) as their license. The links lead to the original datasets and citation information. We selected accelerometer channels, formed or selected windows, resampled them to 128 time points per axis where needed, and derived model predictions, ranks and evaluation summaries. The last column identifies the inputs used for each dataset.

| Dataset and source | Creators and year | Input selection |
|---|---|---|
| [Human Activity Recognition Using Smartphones](https://doi.org/10.24432/C54S4K) | J. Reyes-Ortiz, D. Anguita, A. Ghio, L. Oneto and X. Parra, 2013 | Alternate waist acceleration windows per participant |
| [Daily and Sports Activities](https://doi.org/10.24432/C5C59F) | B. Barshan and K. Altun, 2010 | Torso acceleration from the supplied segments |
| [MHEALTH](https://doi.org/10.24432/C5TW22) | O. Banos, R. Garcia and A. Saez, 2014 | Chest acceleration during labeled activities |
| [WISDM Smartphone and Smartwatch Activity and Biometrics Dataset](https://doi.org/10.24432/C5HK59) | G. Weiss, 2019 | Smartphone acceleration for 18 activities |
| [PAMAP2 Physical Activity Monitoring](https://doi.org/10.24432/C5NW2H) | A. Reiss, 2012 | Chest acceleration from protocol sessions |
| [REALDISP Activity Recognition Dataset](https://doi.org/10.24432/C5GP6D) | O. Banos, M. Toth and O. Amft, 2012 | Back sensor from ideal-placement sessions |
| [Heterogeneity Activity Recognition](https://doi.org/10.24432/C5689X) | H. Blunck, S. Bhattacharya, T. Prentow, M. Kjærgaard and A. Dey, 2015 | Smartphone acceleration, 1,200 windows per user |

## USC-HAD

The [USC Signal and Image Processing Institute](https://sipi.usc.edu/had/) provides the recordings and documentation. The dataset paper is by Mi Zhang and Alexander A. Sawchuk, [USC-HAD: A Daily Activity Dataset for Ubiquitous Activity Recognition Using Wearable Sensors](https://doi.org/10.1145/2370216.2370438), 2012.

We divided right-hip acceleration recordings into nonoverlapping five-second windows. For `Subject14/a3t2.mat`, the filename indicates walking right and the embedded label indicates walking left. The primary analysis followed the filename rule. A sensitivity analysis excluded the trial and refitted classifiers whose training data included it.

Consult USC for the terms governing its source material. The UCI licenses above apply to their respective datasets. This document grants no additional rights over third-party material.
