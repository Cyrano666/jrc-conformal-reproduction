# Refitting classifiers from the original recordings

Use this workflow to train new models from the [source datasets](DATA.md). For an exact comparison against the published calibration results, use the [frozen replay workflow](../README.md). Refitting can produce different probabilities and stopping times across software builds, hardware and source data versions.

## Start with an uncached checkout

Run the commands from the repository root in a fresh working copy, before installing any replay records. Some scripts skip completed fits, while others require an empty prediction directory. Preparation and analysis can overwrite local metadata and summaries. Keep raw recordings, local labels, source indices and training outputs in this separate working copy.

Use a Python 3.12 environment with the training dependencies. The InceptionTime-style network (IT) requires a CUDA-capable GPU and a CUDA-enabled build of the pinned PyTorch version. Check that the environment detects the GPU before training.

```sh
python -m pip install -r revision6/requirements.txt
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

## Prepare the original files

Create the input directories as needed. The scripts expect these paths and archive layouts. If a provider distributes a ZIP inside another ZIP, use the layer indicated below.

| Source | Local path | Expected contents |
|---|---|---|
| UCI HAR | `revision/raw/har.zip` | Outer ZIP containing the dataset ZIP |
| DSADS | `revision/raw/dsads.zip` | Activity, participant and segment paths ending in `.txt` |
| MHEALTH | `revision/raw/mhealth.zip` | Participant `.log` files |
| WISDM | `revision/raw/wisdm.zip` | Outer ZIP containing `wisdm-dataset.zip` |
| PAMAP2 | `revision5/raw/pamap2.zip` | Protocol session files under `Protocol/` ending in `.dat` |
| REALDISP | `revision5/raw/realdisp.zip` | Files ending in `_ideal.log` |
| USC-HAD | `revision6/raw/USC-HAD.zip` | Original directory tree with `USC-HAD/Readme.txt` and trial files |
| HHAR | `confirmation_hhar/raw/Phones_accelerometer.csv` | Extract the phone accelerometer CSV from `Activity recognition exp/` |

## Fit the six development datasets

For the first four datasets, the original training script fits logistic regression (LR) and MiniRocket with logistic regression (MR). A separate command fits IT on those same splits. The next two commands prepare PAMAP2 and REALDISP and fit all three classifiers. These steps yield 249 primary cases across 83 splits.

```sh
python revision/prepare_v2.py
python revision/train_v2.py --models LR MR
python revision5/train_models.py --datasets har dsads mhealth wisdm --models IT
python revision5/prepare_confirmation.py
python revision5/train_models.py --datasets pamap2 realdisp --models LR MR IT
```

## Fit USC-HAD and evaluate the seven datasets

USC-HAD adds 105 cases. The evaluation command includes it explicitly so that the analysis receives all 354 cases. The final command writes fresh summaries under `refit_results/main/`.

```sh
python revision6/prepare_uschad.py
python revision6/train_confirmation.py
python revision6/evaluate.py --datasets har dsads mhealth wisdm pamap2 realdisp uschad
python revision6/analyze.py --output refit_results/main
```

For the optional trial exclusion analysis, run these commands after all 105 primary USC-HAD fits finish. They use the local source indices to remove the disputed trial. Results go to `revision6/schema_sensitivity/`.

```sh
python revision6/schema_sensitivity.py
python revision6/summarize_schema.py
```

## Fit and evaluate HHAR separately

The HHAR protocol yields 45 cases across 15 splits. The analysis writes to `confirmation_hhar/summaries/` in this working copy.

```sh
python confirmation_hhar/prepare.py --csv confirmation_hhar/raw/Phones_accelerometer.csv
python confirmation_hhar/train.py
python confirmation_hhar/evaluate.py
python confirmation_hhar/analyze.py
```

Before comparing estimates, check the retained window counts against Table 2 and confirm that the expected cases finished. Compare results within the same dataset, score, pool size and policy. Record any differences in source files, software or hardware alongside the new estimates.
