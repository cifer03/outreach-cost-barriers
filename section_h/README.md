# Supplementary section H and revised Table S36

Use the packages in the root requirements file and a separate private working directory containing the licensed archives listed in the parent README. Prepare raw73/ as described there. Use the same input releases and a clean working directory for each run.

    CODE=/absolute/path/to/outreach-cost-barriers
    bash "$CODE/section_h/run.sh" full

The runner creates a local src symlink to the code, prepares private inputs and writes private estimates to out/ and plots to art/. Keep all generated files outside version control. The optional summary mode reuses the local CSV files from a completed run. The scripts depend on the root source files from the same commit. Do not use untrusted pickle files.

The main replicate.py entry point calls prepared mode after generating all study inputs. Use prepared only with freshly prepared inputs from the same run. Both full and prepared generate out/history_parts.csv while the individual records are available.

To repeat summaries, inference, checks and artwork in a separate private directory, copy these 12 CSV files from a single completed run into out/ and run the command below. No individual arrays or raw files are read in this mode.

- paired.csv, scenarios.csv, values.csv, cutoff.csv, reclass_parts.csv and history_parts.csv
- refit_HRS.csv, refit_KHP.csv, refit_SHARE.csv, refit_CNperson.csv, refit_CNhh.csv and refit_MX.csv

    bash "$CODE/section_h/run.sh" summary

Missing inputs stop the run. If an older archive lacks history_parts.csv, regenerate the inputs with full mode. Keep the CSV files private.

## Analysis map

- Section F (Tables S9 and S28–S32) uses the root preparation, function_refits.py and function_summary.py scripts. Section G (Tables S43 and S45) uses joint.py. KHP.py constructs family folds before excluding incomplete records.
- Tables S36 and S37 use stability_new.py with 2000 fixed-candidate refits. Use out/fixed.csv instead of the earlier 200-draw higher_need.csv for the updated estimates. Group zh denotes greater need with zero prior payments, ph greater need with positive payments. Retention draws describe instability. They are not independent observations for inference.
- Table S41 uses history.csv and Table S38 uses reclass.csv. Table S39 uses diagnostics.csv and inference.csv. Tables S40 and S44 use pathways.csv. Tables S42 and S46 use scenarios.csv. Table S27 uses values.csv. See inference.csv for multiplicity adjustments and the [numbering crosswalk](../supplement_numbering.csv) for earlier labels. For the two rankings, 35, 45, 36 and 46 give the model numbers paired in each comparison. BH fills barrier places first and HB fills high-spending places first. The numeric suffix is the percentage reserved for barriers in both orders.
- paired_new.py uses draw zero for the original sample and 2000 paired cluster draws per analysis or SHARE imputation. inference.py pools SHARE estimates using Rubin’s rules. In inference.csv, path is the zero-payment share under 36 minus 45. income and payments compare incremental gains under the poverty-based definition with gains under the 10% definition. These contrasts form the 12-test family. holm68 also covers joint, history, places, barrier, high, equal and double. The family column indicates which Bonferroni interval lo and hi describe. valid counts usable draws. A missing case group makes the corresponding contrast undefined. Quantiles in diagnostics.csv describe resampling variability only.
- audit.py checks paired rows, point estimates and both Holm adjustments. art.py draws Fig. 4 and Figs. S6 and S7. To draw Fig. 2, run python "$CODE/section_h/figure2.py" in the directory containing contrast13.csv from the main analysis. Figure 2 uses unrounded coordinates from this file. The submitted graphic used the two-decimal Table 3 coordinates, so marker and interval positions can differ slightly at high magnification. Displayed estimates and inference are unchanged.

All section H comparisons are exploratory. The 12 and 68 tests use 20% capacity. The original family of eight primary contrasts is unchanged.
