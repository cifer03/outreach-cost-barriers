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
- CNperson.py and CNhh.py use H_CHARLS_D_Data.zip, CHARLS2013_Dataset.zip and CHARLS2015r.zip. The 4173 initial random draws preserve the combined-program RNG state in the paired analysis. Stability refits use the original study-specific community count instead. Chinese sampling uses communities.
- MX.py expects raw73/ with master_follow_up_file_2024.dta and the extracted 2012, 2015, 2018 and 2021 A/C/D core, Sect_D_imputed and Income files with their original names.

    python /absolute/path/to/run.py smoke
    python /absolute/path/to/run.py full

Smoke uses the original sample plus two resamples for pipeline testing. Do not use smoke output for inference. Full uses 2000 draws in HRS and KHP, 400 per CHARLS analysis, 200 per SHARE imputation and 1000 in MHAS. Model-based comparisons use the same draw for both rules. assemble.py writes draws.csv and paired/ with aggregate coverage by imputation, draw, rule S3–S6, capacity and outcome. intervals.py constructs the paired refit intervals for Table 4 and S20–S21. switch.py computes target-switch contrasts including Figure 2 and S19. The paired sensitivity intervals for S21 differ from the original Table 3 analysis.

## Full-run outputs and checks

Use separate private directories for smoke and full runs. The full command runs supplement.py after the paired analyses and generates all three main figures in PNG, PDF and SVG. No hand-prepared figure inputs are needed. Each supplementary stage rebuilds the original sample in a temporary directory. Allow space for RAND extraction and use a filesystem supporting symbolic links.

- Table 3 and Figure 1 use contrast13.csv. Standard errors use the first 1000 HRS and 400 KHP refits, 400 per CHARLS sample and 200 per SHARE imputation with Rubin pooling. MHAS uses 1000 family-level exponential multipliers with scores and allocations held fixed. The eight intervals use Bonferroni adjustment and the p values use Holm adjustment.
- Figure 2 and Table S19 use the paired comparisons in switches.csv. Table 4 and Tables S20–S21 use intervals.csv.
- Figure 3 uses retention.csv. For each model, 100 refits score the original eligible population. Retention is measured separately by prior payment status at 20% capacity. The legacy stability.py helper is optional and requires source34.csv and source36.csv.
- Table S23 contrasts in fixed_lists.csv use 2000 cluster draws with lists and observation weights held fixed. The two columns refer to paired outcomes and all known barrier outcomes. These draws do not include model-fitting uncertainty.
- Tables S24 and S25 use components.csv and share_countries.csv. The latter gives country codes and means across five imputations.

Run python /absolute/path/to/run.py verify to repeat output checks without refitting. These checks test dimensions, finite values, contrast identities and figure presence. They cannot validate the provenance of the input archives. Use a new directory for a different data release.

## Limits

The full command does not regenerate every secondary analysis or supplementary figure. In particular, eligibility.py checks the 36 adjusted tests in S22 given private MX_allocation.csv and MX_tests.csv. It does not generate the 3000 original household replicates. Do not redistribute restricted survey materials.

## Reproducing the revised analysis

KHP.py assigns linked families to folds before removing baseline observations with missing functional status or self-rated health. It filters the corresponding family indices at the same time. This preserves fold assignments and allows eligible observations from other years to contribute. Regenerate all Korean outputs after updating the code. Do not mix earlier summaries for Figures 1 and 3 with the revised sample.
