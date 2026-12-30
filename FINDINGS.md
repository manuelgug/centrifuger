# Findings

Baseline: upstream master 5c488f3 (v1.2.2-r390). `classification` is all the changes together (branch `perf/classification`). Medians, Intel i7-10700K. Every output is the same as the one of the baseline, byte by byte, so the accuracy does not change.

## Index construction

| Step | Set | Threads | Seconds before | after | CPU seconds before | after | Peak MB before | after | Runs |
|---|---|---|---|---|---|---|---|---|---|
| build | `genomes` | 1 | 118.31 | 20.34 (5.8x) | 117.8 | 20.0 (5.9x) | 471 | 253 (-46%) | 2 |
| build | `genomes` | 4 | 30.64 | 5.74 (5.3x) | 103.0 | 20.7 (5.0x) | 1282 | 273 (-79%) | 3 |
| build | `genomes` | 8 | 19.08 | 3.21 (5.9x) | 106.9 | 20.7 (5.2x) | 2155 | 286 (-87%) | 2 |
| build | `protein` | 4 | 9.81 | 2.40 (4.1x) | 22.8 | 6.8 (3.4x) | 926 | 152 (-84%) | 3 |
| build | `strains` | 4 | 218.38 | 38.08 (5.7x) | 785.3 | 135.8 (5.8x) | 2208 | 1022 (-54%) | 2 |

Step by step, each version includes the one before:

| Version | `genomes`, 1 threads | `genomes`, 4 threads | `genomes`, 8 threads | `protein`, 4 threads | `strains`, 4 threads |
|---|---|---|---|---|---|
| master | 118.3 s, 471 MB | 30.6 s, 1282 MB | 19.1 s, 2155 MB | 9.8 s, 926 MB | 218.4 s, 2208 MB |
| pr_bwt_threads | not measured | 27.0 s, 1304 MB (1.1x, +2% memory) | not measured | 7.9 s, 926 MB (1.2x, +0% memory) | not measured |
| pr_suffix_sorting | not measured | 5.8 s, 273 MB (5.3x, -79% memory) | not measured | 2.3 s, 151 MB (4.3x, -84% memory) | not measured |
| classification | 20.3 s, 253 MB (5.8x, -46% memory) | 5.7 s, 273 MB (5.3x, -79% memory) | 3.2 s, 286 MB (5.9x, -87% memory) | 2.4 s, 152 MB (4.1x, -84% memory) | 38.1 s, 1022 MB (5.7x, -54% memory) |

- Most of the gain is in the suffix sorting: integer keys instead of comparing the text, and blocks with their exact size in one buffer for all the threads.
- The compression of the BWT alone saves some time and no memory.
- `--build-mem` close to the minimum is slow.

## Classification

| Step | Set | Threads | Seconds before | after | CPU seconds before | after | Peak MB before | after | Runs |
|---|---|---|---|---|---|---|---|---|---|
| classify | `genomes` | 1 | 16.01 | 6.50 (2.5x) | 16.0 | 6.5 (2.5x) | 74 | 74 (+1%) | 2 |
| classify | `genomes` | 4 | 4.33 | 1.82 (2.4x) | 16.5 | 6.6 (2.5x) | 77 | 78 (+1%) | 3 |
| classify | `genomes` | 8 | 2.56 | 1.11 (2.3x) | 16.9 | 7.2 (2.3x) | 89 | 89 (+0%) | 2 |
| classify | `protein` | 4 | 4.95 | 2.44 (2.0x) | 19.0 | 9.2 (2.1x) | 58 | 59 (+2%) | 3 |
| classify | `strains` | 4 | 14.85 | 6.55 (2.3x) | 57.2 | 25.1 (2.3x) | 234 | 235 (+0%) | 3 |

- Before, about 80% of the time was spent in the memory reads of the rank queries. Searching 32 reads together hides most of that latency.
- With a very small index that fits in the cache the gain is smaller.

These times are from slightly earlier commits than the ones in `bin/ARMS.tsv`. The later changes are corrections of special cases (checkpoints, `-k 0`, run blocks longer than the BWT) and `-std=c++11` in the Makefile. The times of the set `genomes` with 4 threads were measured again with the final commits, and are the same within 3% (`results/speed/recheck.tsv`).

## Compressed reads
500,000 real read pairs in `.gz` files, before and after all the changes:

| Step | Set | Threads | Seconds before | after | CPU seconds before | after | Peak MB before | after | Runs |
|---|---|---|---|---|---|---|---|---|---|
| classify, `.gz` reads | `real` | 4 | 10.48 | 5.63 (1.9x) | 34.6 | 16.9 (2.1x) | 77 | 78 (+1%) | 3 |
| classify, `.gz` reads | `real` | 8 | 5.31 | 2.69 (2.0x) | 35.5 | 18.0 (2.0x) | 89 | 90 (+1%) | 3 |
| classify, `.gz` reads | `real` | 16 | 3.23 | 2.16 (1.5x) | 42.1 | 26.9 (1.6x) | 120 | 121 (+1%) | 3 |

## Taxonomic results
Every read has the same taxa, sequences and scores as with the baseline in all the sets, and the abundances of `centrifuger-quant` are the same ([report](results/reports/taxa_classification_vs_master.md)). So the accuracy is the one of the baseline.

## Tried and not used
- Sorting the small groups of similar suffixes together with prefetching, as in the classification: correct, but 21% slower with many similar genomes. The time is spread over many small steps there.
- One thread for each input file (read 1, read 2, barcodes, UMIs): correct, but without a clear gain. With compressed real reads and all the other changes, it was about 10% faster with 16 threads and 17% slower with 8 (medians of 3 runs, with differences of 5-7% between equal programs). It could be useful with many more threads, which I could not test.

## Bugs
20 regression tests that fail with upstream master pass (they are in `tests/run_tests.sh` of my branch [`perf/classification`](https://github.com/manuelgug/centrifuger/tree/perf/classification/tests), which has all the changes together): `barcode_frequency_in_header`, `checkpoint_of_other_input`, `checkpoint_truncated`, `duplicate_uncategorized_names`, `ignore_taxid_not_in_tree`, `long_lines_in_name_table`, `long_reads_are_written`, `merge_single_end`, `missing_index`, `missing_read_file`, `no_classification_file`, `no_reference_file`, `output_checked_first`, `segment_longer_than_read`, `size_table_header`, `tree_without_last_bar`, `truncated_fastq`, `truncated_gzip`, `truncated_index`, `whitelist_long_barcode_read`. No test that passed before fails. What they are is described in the branches `pr/build-crashes`, `pr/input-checks`, `pr/barcode-memory` and `pr/quant-inputs`.

## Upstream pull request #118
Same output. Construction: 30.2 s instead of 30.6 s (`genomes`), 9.7 s instead of 9.8 s (`protein`). Classification: 4.3 s instead of 4.3 s (`genomes`), 4.9 s instead of 5.0 s (`protein`), 14.6 s instead of 14.8 s (`strains`).

## Not covered
- Databases of the size of RefSeq. The largest set has 600 Mbp.
