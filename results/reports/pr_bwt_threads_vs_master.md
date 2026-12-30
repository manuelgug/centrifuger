# pr_bwt_threads against master

`pr_bwt_threads`: 3633ac4b59, Compress the BWT with several threads and without copies of it  
`master`: 5c488f3, upstream v1.2.2-r390, the baseline

## Regression tests
From `classification`, run with the programs of both versions.

- `master`: 20 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- `pr_bwt_threads`: 20 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- fixed by `pr_bwt_threads`: 0

## Index

| Set | Files | Seconds | CPU seconds | Peak MB |
|---|---|---|---|---|
| genomes | same | 31.43 → 27.38 | 107.15 → 101.04 | 1292 → 1307 |
| protein | same | 9.94 → 8.19 | 23.98 → 22.64 | 926 → 926 |

## Classification

| Set | Reads, options | Output | Seconds | Species % | Genome % | Unclassified % | Random reads classified % |
|---|---|---|---|---|---|---|---|
| genomes | sim default | same | 4.45 → 4.5 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim k5 | same | 4.45 → 4.62 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim nodust | same | 4.12 → 4.26 | 99.816 | 75.053 | 0.018 | 0.02 |
| genomes | sim merge | same | 4.94 → 5.01 | 99.816 | 75.056 | 0.018 | 0.02 |
| genomes | long default | same | 1.22 → 1.26 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long k5 | same | 1.24 → 1.35 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long nodust | same | 1.2 → 1.33 | 100.0 | 93.431 | 0.0 | 0.0 |
| protein | sim default | same | 5.65 → 5.39 | 70.497 | 37.461 | 27.935 | 0.0 |
| protein | sim k5 | same | 5.67 → 5.47 | 70.497 | 37.46 | 27.935 | 0.0 |

Seconds and memory are from one run each, so they are only a first idea. `scripts/bench.py` measures the speed.
