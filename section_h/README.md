# Supplementary section H and revised Table S29

Use the packages in the root requirements file and a separate private working directory containing the licensed archives listed in the parent README. Prepare raw73/ as described there. Use the same input releases and a clean working directory for each run.

    CODE=/absolute/path/to/outreach-cost-barriers
    bash "$CODE/section_h/run.sh" full

The runner creates a local src symlink to the code, prepares private inputs and writes private estimates to out/ and plots to art/. Keep all generated files outside version control. The optional summary mode reuses the local CSV files from a completed run. The scripts depend on the root source files from the same commit. Do not use untrusted pickle files.

## Analysis map

- Section F uses the root preparation, function_refits.py and function_summary.py scripts. Section G uses joint.py. KHP.py constructs family folds before excluding incomplete records.
- Tables S29 and S42 use stability_new.py with 2000 fixed-candidate refits. Use out/fixed.csv instead of the earlier 200-draw higher_need.csv for the updated estimates. Group zh denotes greater need with zero prior payments, ph greater need with positive payments. Retention draws describe instability. They are not independent observations for inference.
- S38 and S39 use history.csv and reclass.csv. S40 uses diagnostics.csv and inference.csv. S41 and S43 use pathways.csv. S44 and S45 use scenarios.csv. S46 uses values.csv. For the two rankings, 35, 45, 36 and 46 give the model numbers paired in each comparison. BH fills barrier places first and HB fills high-spending places first. The numeric suffix is the percentage reserved for barriers in both orders.
- paired_new.py uses draw zero for the original sample and 2000 paired cluster draws per analysis or SHARE imputation. inference.py pools SHARE estimates using Rubin’s rules. In inference.csv, path is the zero-payment share under 36 minus 45. income and payments compare incremental gains under the poverty-based definition with gains under the 10% definition. These contrasts form the 12-test family. holm68 also covers joint, history, places, barrier, high, equal and double. The family column indicates which Bonferroni interval lo and hi describe. valid counts usable draws. A missing case group makes the corresponding contrast undefined. Quantiles in diagnostics.csv describe resampling variability only.
- audit.py checks paired rows, point estimates and both Holm adjustments. art.py draws Fig. 4 and Figs. S6 and S7. To draw Fig. 2, run python "$CODE/section_h/figure2.py" in the directory containing contrast13.csv from the main analysis.

All section H comparisons are exploratory. The 12 and 68 tests use 20% capacity. The original family of eight primary contrasts is unchanged.
