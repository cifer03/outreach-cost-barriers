# Fixed-capacity outreach for older adults
Code-only research companion for five longitudinal cohorts. This repository contains no survey files, participant records, fitted models, actual result tables, bootstrap draws or study figures. The example is generated in memory and illustrates model ranking and fractional allocation. Its numbers are fictional and cannot be used as study estimates.

## Quick start
Use Python 3.12 on Linux with the fork start method. Install the requirements in a virtual environment.

    python -m pip install -r requirements.txt
    python run.py demo

The demo compares coverage of two simulated outcomes at a fixed quota on a held-out sample. It illustrates a simplified analysis without survey weights or clustered inference.

## Licensed data
Apply independently to each survey custodian. Store authorised inputs and all outputs in a private directory outside the repository. Run there with the absolute path to run.py. Files with the same output names will be overwritten. Do not commit this directory, extracted files, logs or intermediate results.

- HRS.py uses randhrs1992_2022v2_STATA.zip, h18sta.zip and h20sta.zip. RAND is extracted to review/.
- KHP.py uses KHP+2020_sas.zip through KHP+2024_sas.zip, second panel version 2.5.
- SHARE.py uses waves 5 and 6, one sharew*_rel9*stata.zip archive per wave and five imputations.
- CNperson.py and CNhh.py use H_CHARLS_D_Data.zip, CHARLS2013_Dataset.zip and CHARLS2015r.zip. The 4173 initial random draws preserve the historical combined-program RNG state. Chinese sampling uses communities.
- MX.py expects raw73/ with master_follow_up_file_2024.dta and the extracted 2012, 2015, 2018 and 2021 A/C/D core, Sect_D_imputed and Income files with their original names.

    python /absolute/path/to/run.py smoke
    python /absolute/path/to/run.py full

Smoke uses the original sample plus two resamples for pipeline testing. Do not use smoke output for inference. Full uses 2000 draws in HRS and KHP, 400 per CHARLS analysis, 200 per SHARE imputation and 1000 in MHAS. Model-based comparisons use the same draw for both rules. assemble.py writes draws.csv and paired/ with aggregate coverage by imputation, draw, rule S3–S6, capacity and outcome. intervals.py constructs the paired refit intervals for Table 4 and S20–S21. switch.py computes target-switch contrasts including Figure 2 and S19. The paired sensitivity intervals for S21 differ from the original Table 3 analysis.

## Scope and additional local inputs
The full command covers the paired refit pipeline. It does not regenerate every supplementary analysis. Run figures.py separately for graphics after preparing the necessary private inputs. Figure 2 is generated from the extended target-switch estimates. Figures 1 and 3 are skipped when the additional inputs below are absent.

- Figure 1 requires contrast13.csv with label, high, access, estimate, lower and upper. Use percentage points and the original simultaneous intervals. Rows are matched by label. Europe and United States are accepted aliases for SHARE and USA. See figures.py for label checks.
- Figure 3 uses retention.csv with study, zero3, zero4, positive3 and positive4 expressed as percentages. Study keys are KHP, SHARE, HRS, CNperson, CNhh, MX2012, MX2015 and MX2018. stability.py constructs it from private 20% capacity summaries source34.csv and source36.csv. The former requires study, rule, across, overlap, stable and gain19–gain21. The latter requires study, part, rule, group, flag, draw, shared, original and n. The 100 list-stability refits are separate from the case-coverage refits.
- eligibility.py checks the 36 adjusted tests in S22 given private MX_allocation.csv and MX_tests.csv. It does not generate the 3000 original household replicates.

The full command requires all five authorised datasets. Run individual study scripts with the environment variable B set to the desired draw count for a single study. Do not redistribute restricted survey materials.

## Reproducing the revised analysis

KHP.py assigns linked families to folds before removing baseline observations with missing functional status or self-rated health. It filters the corresponding family indices at the same time. This preserves fold assignments and allows eligible observations from other years to contribute. Regenerate all Korean outputs after updating the code. Do not mix earlier summaries for Figures 1 and 3 with the revised sample.

The full run also writes components.csv (pointwise intervals for the two gains at 20% capacity, Table S24) and share_countries.csv (country codes and means across the five imputations, Table S25). The latter is also generated in smoke mode. The paired refit pipeline rebuilds lists. Table S23 uses fixed lists and weights and is outside this pipeline. The synthetic demonstration requires no survey data.
