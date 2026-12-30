# pr_quant_inputs against master

`pr_quant_inputs`: 7da62f2194, Fix centrifuger-quant with a header in the size table or without -c  
`master`: 5c488f3, upstream v1.2.2-r390, the baseline

## Regression tests
From `classification`, run with the programs of both versions.

- `master`: 20 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_classification_file, no_reference_file, output_checked_first, segment_longer_than_read, size_table_header, tree_without_last_bar, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- `pr_quant_inputs`: 13 failed: barcode_frequency_in_header, checkpoint_of_other_input, checkpoint_truncated, long_reads_are_written, merge_single_end, missing_index, missing_read_file, no_reference_file, segment_longer_than_read, truncated_fastq, truncated_gzip, truncated_index, whitelist_long_barcode_read
- fixed by `pr_quant_inputs`: 7: duplicate_uncategorized_names, ignore_taxid_not_in_tree, long_lines_in_name_table, no_classification_file, output_checked_first, size_table_header, tree_without_last_bar

## Index

| Set | Files | Seconds | CPU seconds | Peak MB |
|---|---|---|---|---|
| genomes | same | 31.43 → 29.81 | 107.15 → 101.89 | 1292 → 1281 |
| protein | same | 9.94 → 9.6 | 23.98 → 23.04 | 926 → 926 |

## Classification

| Set | Reads, options | Output | Seconds | Species % | Genome % | Unclassified % | Random reads classified % |
|---|---|---|---|---|---|---|---|
| genomes | sim default | same | 4.45 → 4.32 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim k5 | same | 4.45 → 4.39 | 99.816 | 75.06 | 0.018 | 0.02 |
| genomes | sim nodust | same | 4.12 → 4.12 | 99.816 | 75.053 | 0.018 | 0.02 |
| genomes | sim merge | same | 4.94 → 4.99 | 99.816 | 75.056 | 0.018 | 0.02 |
| genomes | long default | same | 1.22 → 1.23 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long k5 | same | 1.24 → 1.24 | 100.0 | 93.396 | 0.0 | 0.0 |
| genomes | long nodust | same | 1.2 → 1.17 | 100.0 | 93.431 | 0.0 | 0.0 |
| protein | sim default | same | 5.65 → 4.9 | 70.497 | 37.461 | 27.935 | 0.0 |
| protein | sim k5 | same | 5.67 → 4.97 | 70.497 | 37.46 | 27.935 | 0.0 |

Seconds and memory are from one run each, so they are only a first idea. `scripts/bench.py` measures the speed.
