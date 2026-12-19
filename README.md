# Fixed-capacity outreach for older adults
Code-only research companion for five longitudinal cohorts. This repository contains no survey files, participant records, fitted models, actual result tables, bootstrap draws or study figures. The example is generated in memory and illustrates model ranking and fractional allocation. Its numbers are fictional and cannot be used as study estimates.

## Current analysis

See [Section H](section_h/README.md) for the 2000-refit update to S29, Tables S38–S46, Fig. 4 and Figs. S6–S7. The original scripts remain available for the earlier analyses. In the current manuscript, Figure 1 describes the design and outcome overlap, Figure 2 shows coverage gains and Figure 3 presents the functional comparisons.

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

Smoke uses the original sample plus two resamples for pipeline testing. Do not use smoke output for inference. Full uses 2000 draws in HRS and KHP, 400 per CHARLS analysis, 200 per SHARE imputation and 1000 in MHAS. Model-based comparisons use the same draw for both rules. assemble.py writes draws.csv and paired/ with aggregate coverage by imputation, draw, rule S3–S6, capacity and outcome. intervals.py constructs the paired refit intervals for Table 4 and S20–S21. switch.py computes target-switch contrasts including supplementary Figure S4 and S19. The paired sensitivity intervals for S21 differ from the original Table 3 analysis.

## Core outputs and checks (legacy numbering)

Use separate private directories for smoke and full runs. The full command runs supplement.py after the paired analyses and generates the three legacy figures in PNG, PDF and SVG. No hand-prepared figure inputs are needed. Each supplementary stage rebuilds the original sample in a temporary directory. Allow space for RAND extraction and use a filesystem supporting symbolic links.

- Table 3 and current Figure 2 use contrast13.csv. Standard errors use the first 1000 HRS and 400 KHP refits, 400 per CHARLS sample and 200 per SHARE imputation with Rubin pooling. MHAS uses 1000 family-level exponential multipliers with scores and allocations held fixed. The eight intervals use Bonferroni adjustment and the p values use Holm adjustment.
- Figure 2 and Table S19 use the paired comparisons in switches.csv. Table 4 and Tables S20–S21 use intervals.csv.
- Figure 3 uses retention.csv. For each model, 100 refits score the original eligible population. Retention is measured separately by prior payment status at 20% capacity. The legacy stability.py helper is optional and requires source34.csv and source36.csv.
- Table S23 contrasts in fixed_lists.csv use 2000 cluster draws with lists and observation weights held fixed. The two columns refer to paired outcomes and all known barrier outcomes. These draws do not include model-fitting uncertainty.
- Tables S24 and S25 use components.csv and share_countries.csv. The latter gives country codes and means across five imputations.

Run python /absolute/path/to/run.py verify to repeat output checks without refitting. These checks test dimensions, finite values, contrast identities and figure presence. They cannot validate the provenance of the input archives. Use a new directory for a different data release.

## Limits

The core command covers the paired analysis and legacy figures. Use the additional steps below for the revised analyses. This repository does not typeset the manuscript, redraw the new composite panels or reconstruct questionnaire wording from raw data. Do not redistribute restricted survey materials.

## Reproducing the revised analysis

KHP.py assigns linked families to folds before removing baseline observations with missing functional status or self-rated health. It filters the corresponding family indices at the same time. This preserves fold assignments and allows eligible observations from other years to contribute. Regenerate all Korean outputs after updating the code. Do not mix earlier summaries for Figures 1 and 3 with the revised sample.

## Full replication for the revised manuscript

Use a new private directory with the licensed archives above and the additional 2024 MHAS core and imputed D files specified below. The MHAS files must be in raw73/. Python 3.12 and the pinned packages are required. Use Linux x86-64 with AVX2 and a filesystem supporting symbolic links. Run from the private directory, using the absolute path to the repository.

    python /absolute/path/to/repository/replicate.py

The runner checks the RAND extract byte for byte and calls the core and extended analyses, historical sensitivity modules, integrity checks and summary exporter. It runs several independent studies concurrently. Logs in logs/ and all intermediate files must stay on the authorised machine. Use a fresh directory for a second run. The compact checks in verify_supplement.py compare independently calculated quantities. They do not read a submitted manuscript.

### Additional analyses and numbering

- S3 uses us_line.py and kr_line.py. In the original US implementation, families absent from the analysis cohort received numbers after sorting reference respondents by income net of payments. An unstable quicksort can assign different numbers to ties on AVX-512. us_line.py selects the historical AVX2 path before importing NumPy, then checks a SHA-256 digest of the integer mapping. A mismatch stops execution. This setting is local to the US poverty-line script. Do not bypass the check or change the substantive income definition.
- S4 uses joint40.py and pool40.py. S5 uses scales.py. charls_source.py and eu_source.py supply historical model definitions to these analyses.
- S6–S9, S12 and S26–S27 use diagnostics.py, mx23.py and observation_refits.py. SHARE eligibility starts before applying spending completeness restrictions. KHP retains the original family folds. The first KHP interval trains the model. Three subsequent intervals contribute to the reported validation effects.
- S10 and S11 use audit24.py and denom25.py. S13 describes questionnaire variables and routing. It has no fitted estimates. S14 and S15 use mx30.py and mx32.py. These files preserve the joint household multiplier sequence and distinguish changes to ranking and evaluation.
- S16 and S18 use detail.py with 100 refits per analysis or imputation. It also generates the flow and retention files. S17 uses near_capacity.py. The reference column in S20 uses legacy_intervals.py with the first 400 US and Korean draws, paired SHARE and Chinese draws, and 1000 conditional MHAS multipliers. The paired-refit column uses intervals.py.
- S19 and S21–S25 are covered by the core and eligibility scripts. S28–S37 use age/sex, functional and joint-ranking extensions described below. The 2021–24 MHAS window contributes no paired spending outcome.
- summaries/ contains selected aggregate files to aid inspection. For unknown outcomes, other1 refers to other individual records in Korea, health module records in SHARE, living nonrespondents in China and the USA, and proxy interviews in MHAS. other2 is used for SHARE cover-only records and Chinese unknown vital status. residual is the remainder. SHARE counts are averaged across imputations and Korean validation counts are summed across follow-up periods.
- Legacy figure numbering below applies to run.py full only. Composite figure layouts and article text are outside the computational pipeline. The scripts produce the underlying statistics.

## Selected extended modules for manual use on Linux

Use one new private directory containing only licensed inputs, outside the repository. For the fourth eligibility window also place the 2024 MHAS core (sect_a_c_d_e_pc_f_h_i_2024.dta) and sect_d_imputed_2024.dta in raw73/. Use the original case and names for the other releases. Do not reuse cached arrays, generated scripts or pickle files from other runs. Work on a filesystem supporting symbolic links. A pre-extracted review/randhrs1992_2022v2.dta must be identical to the archive member.

Run these commands from that directory, setting CODE to the absolute path of the repository. Use bash with the same virtual environment throughout.

    set -eu
    CODE=/absolute/path/to/repository
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 WORKERS=2
    export STUDY_JOBS=1 REFIT_JOBS=3
    python "$CODE/run.py" full
    python "$CODE/prepare_outreach.py" CNhh CNperson MX HRS KHP SHARE
    python "$CODE/joint.py"
    python "$CODE/near_capacity.py"
    python "$CODE/mx_flow.py"
    for study in SHARE MX KHP HRS CNhh CNperson; do python "$CODE/list_retention.py" "$study"; done
    python "$CODE/function_refits.py"
    python "$CODE/function_summary.py"
    python "$CODE/thresholds.py"
    python "$CODE/thresholds.py" combine
    python "$CODE/mx_eligibility.py"
    python "$CODE/eligibility.py"
    python "$CODE/reproduce_S28_S29.py"
    python "$CODE/age_mx.py" fit
    python "$CODE/age_mx.py" combine
    bash B/run.sh CNhh CNperson HRS KHP SHARE
    python "$CODE/HRS_yield_refit.py"
    python "$CODE/run.py" verify
    python "$CODE/verify_extended.py"

STUDY_JOBS controls concurrent studies. Set it to 2 if memory permits. Run the blocks once. The Linux MHAS adapter reads the freshly generated MX_B1000.cmd Python section and runs all draws locally. Do not execute a downloaded launcher. The original Windows launchers are optional.

- KHP fixed-list intervals in S23 use seeds 1 through 2000, one per linked-family resample, to match the revised audit. Other fixed-list comparisons retain the continuous stream seeded with 8051.
- thresholds.csv gives 10%, 25% and poverty-line contrasts with unadjusted p values. Fixed poverty lines are not re-estimated inside each draw.
- MX_tests.csv and MX_allocation.csv cover S22 with 3000 draws per window. age_sex.csv and higher_need.csv cover S28 and the earlier 200-refit S29. retention.csv is reserved for the full population.
- counts.csv, results.csv, equity.csv, func/coverage.csv and func/contrasts.csv support the four revised main figures and the subgroup and joint-ranking tables. Functional refits use 1000 draws per study analysis or 500 per SHARE imputation.
- All generated files stay private. Verification checks internal identities and draw counts. It cannot certify that the authorised input release is correct.
- flow_*.csv and list_*.csv give follow-up counts and all-participant retention for supplementary figures S2 and S3. Capacities in list files use percentage units. The 2021–24 MHAS window has no paired high-spending endpoint.
