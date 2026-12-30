# pr_speed against master

`pr_speed`: b11eb251d8, Keep the original reads for --un and --cl  
`master`: 5c488f3, upstream v1.2.2-r390, the baseline

## Regression tests
From `classification`, run with the programs of both versions.

- `master`: 20 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- `pr_speed`: 18 failed: barcode_frequency_in_header, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- fixed by `pr_speed`: 2: checkpoint_of_other_input, checkpoint_truncated

## Index

| Set | Files | Seconds | CPU seconds | Peak MB |
|---|---|---|---|---|
| genomes | same | 31.43 → 5.45 | 107.15 → 20.56 | 1292 → 274 |
| protein | same | 9.94 → 2.1 | 23.98 → 6.87 | 926 → 152 |
| strains | same | 217.59 → 37.83 | 780.9 → 136.47 | 2135 → 1023 |

## Classification

| Set | Reads, options | Output | Seconds | Species % | Genome % | Unclassified % | Random reads classified % |
|---|---|---|---|---|---|---|---|
| genomes | sim default | same | 4.45 → 1.81 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim k5 | same | 4.45 → 1.85 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim nodust | same | 4.12 → 1.66 | 99.816 | 75.053 | 0.018 | 0.02 |
| genomes | sim merge | same | 4.94 → 2.45 | 99.816 | 75.056 | 0.018 | 0.02 |
| genomes | long default | same | 1.22 → 0.56 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long k5 | same | 1.24 → 0.56 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long nodust | same | 1.2 → 0.51 | 100.0 | 93.431 | 0.0 | 0.0 |
| protein | sim default | same | 5.65 → 2.46 | 70.497 | 37.461 | 27.935 | 0.0 |
| protein | sim k5 | same | 5.67 → 2.52 | 70.497 | 37.46 | 27.935 | 0.0 |
| strains | sim default | same | 15.15 → 6.6 | 99.902 | 66.443 | 0.018 | 0.033 |
| real | real default | same | 9.36 → 4.19 |  |  | 0.121 |  |

Seconds and memory are from one run each, so they are only a first idea. `scripts/bench.py` measures the speed.
