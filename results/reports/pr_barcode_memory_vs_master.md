# pr_barcode_memory against master

`pr_barcode_memory`: bece3d6d0d, Fix memory errors with barcodes  
`master`: 5c488f3, upstream v1.2.2-r390, the baseline

## Regression tests
From `classification`, run with the programs of both versions.

- `master`: 20 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- `pr_barcode_memory`: 17 failed: checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index
- fixed by `pr_barcode_memory`: 3: barcode_frequency_in_header, segment_longer_than_read, whitelist_long_barcode_read

## Index

| Set | Files | Seconds | CPU seconds | Peak MB |
|---|---|---|---|---|
| genomes | same | 31.43 → 29.91 | 107.15 → 101.89 | 1292 → 1284 |
| protein | same | 9.94 → 9.57 | 23.98 → 22.97 | 926 → 926 |

## Classification

| Set | Reads, options | Output | Seconds | Species % | Genome % | Unclassified % | Random reads classified % |
|---|---|---|---|---|---|---|---|
| genomes | sim default | same | 4.45 → 4.36 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim k5 | same | 4.45 → 4.39 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim nodust | same | 4.12 → 4.13 | 99.816 | 75.053 | 0.018 | 0.02 |
| genomes | sim merge | same | 4.94 → 5.01 | 99.816 | 75.056 | 0.018 | 0.02 |
| genomes | long default | same | 1.22 → 1.26 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long k5 | same | 1.24 → 1.28 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long nodust | same | 1.2 → 1.18 | 100.0 | 93.431 | 0.0 | 0.0 |
| protein | sim default | same | 5.65 → 4.93 | 70.497 | 37.461 | 27.935 | 0.0 |
| protein | sim k5 | same | 5.67 → 4.96 | 70.497 | 37.46 | 27.935 | 0.0 |

Seconds and memory are from one run each, so they are only a first idea. `scripts/bench.py` measures the speed.
