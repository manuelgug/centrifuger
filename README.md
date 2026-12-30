# Centrifuger evaluation

Compares any revision of [Centrifuger](https://github.com/mourisl/centrifuger) with a baseline: are the index and the classification the same, how accurate is it, how fast, and how much memory does it need.
The findings so far are in [FINDINGS.md](FINDINGS.md).

## Evaluate a revision
Once per computer (needs g++, make, zlib, curl, unzip and Python 3.9 or later, nothing else):

    git clone -b centrifuger_eval --single-branch https://github.com/manuelgug/centrifuger centrifuger_eval && cd centrifuger_eval
    scripts/get_data.sh       # makes all references and reads from public sources and checks them (220 MB download, 2 GB of disk)

Then for each revision (branch, tag or commit of `../centrifuger`, or of `$CENTRIFUGER_REPO`; cloned if missing):

    scripts/eval.py <revision> --quick          # 2 sets: a first look, about a minute per version
    scripts/eval.py <revision>                  # all 4 sets: the evidence, some minutes per version
    scripts/eval.py <revision> --expect-same    # speedups and refactors: fails if any index or classification changes
    scripts/eval.py <revision> --against pr118  # another baseline than upstream master
    scripts/bench.py master <revision>          # speed and memory with repeats, on an idle computer
    scripts/compare_taxa.py master <revision>   # taxonomy of every read and abundance profiles, after eval.py
    scripts/forget.sh <name>                    # remove a version, to evaluate a newer commit with the same name
    scripts/speed_table.py master <arm>         # before and after table from those runs
    scripts/cumulative_table.py master <arm> <arm>   # the same for versions that build on each other
    scripts/random_cases.py master <arm>        # small random references, options and reads: the same index and classification?
    scripts/sanitize.sh <arm>                   # memory errors and data races on the example data

Upstream pull requests work too: `scripts/eval.py upstream_pull/118`.

The report goes to `results/reports/<new>_vs_<baseline>.md` and the scores to `results/arms/<arm>/<set>.json`. Commit both, and `bin/ARMS.tsv`.
The scores of the baseline are in git, so a new revision can be compared without running the baseline again (its seconds are then from the computer where it was run).

## What is compared
| Set | Index | Reads |
|---|---|---|
| `genomes` | 25 genomes, 134 Mbp: 15 complete genomes of NCBI (`setup/genomes.tsv`) and the 10 of ZymoBIOMICS, with drafts of two yeasts | 200,000 simulated pairs of 2x150 bp with 1% errors; 3,000 long reads of 2-10 kb with 5% errors |
| `protein` | open reading frames of the prokaryotes in `genomes`, 34 M amino acids | the same simulated pairs, translated search |
| `strains` | `genomes` and copies of them with 0.1-10% substitutions, 600 Mbp | 300,000 simulated pairs |
| `real` | the index of `genomes` | the first 500,000 pairs of ERR2984773 (ZymoBIOMICS mock, MiSeq) |

- **Index:** SHA-256 of the `.1`, `.2` and `.3.cfr` files. The `.4.cfr` file has the date, so it is not compared.
- **Classification:** SHA-256 of the output with the default options and with `-k 5`, `--no-dust` and `--merge-readpair`.
- **Accuracy** (simulated reads): share of the reads whose results are all in the right species, and share with exactly the right genome. 5% of the simulated reads are random sequence and should stay unclassified.
- **Regression tests:** `tests/run_tests.sh` of the new revision, if it has one, with the programs of both versions. For a branch without them, `--tests-from <arm>` takes the ones of another version.

## Why the results can be repeated
- A version name always stands for one commit (`bin/ARMS.tsv`). A new revision gets the name `r_<commit>`, or the one of `--name`.
- All the data is checked against `setup/data.tsv` before use. Simulations have fixed seeds and only use `random()` of Python, which gives the same numbers in every version.
- Every score has a key of the data and the options. Scores with another key are made again.
- `bench.py` runs one program at a time, in alternating order, on the same index for all the versions. It waits for the CPU to cool down before each run, and pauses the program if the CPU gets too hot; the pauses are counted in the table and are not part of the seconds.

Not covered: databases of the size of RefSeq (the largest set has 600 Mbp), barcodes with real single-cell data, and other compilers. Seconds only compare versions run on the same computer.

## Folders
| Folder | Content |
|---|---|
| `scripts/` | `get_data.sh`, `make_data.py`, `check_data.py`: the data. `eval.py`, `compare_taxa.py`, `random_cases.py`, `sanitize.sh`: the checks. `bench.py`, `speed_table.py`, `cumulative_table.py`: the speed. `common.py`: shared code |
| `setup/` | the sets, the genomes, the checksums of the data |
| `bin/ARMS.tsv` | the versions compared and their commits; `bin/<arm>`, `src/<arm>` have their programs and source (not in git) |
| `results/` | scores, reports and speed |
| `data/`, `work/` | data, indexes and classifications (not in git) |

To add a set: make its files in `make_data.py`, add it to `setup/sets.tsv` and to `READS` in `common.py`, run `scripts/check_data.py --write`, and commit `setup/data.tsv`.
