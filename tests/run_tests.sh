#!/bin/bash
# Regression tests on the example data. Takes a few seconds.
# Usage: tests/run_tests.sh [directory with the executables]    (default: the repository)
# The cases do not depend on each other and run at the same time, at most $JOBS (default 4).

ROOT=$(cd "$(dirname "$0")/.." && pwd)
BIN=$(cd "${1:-$ROOT}" && pwd)
JOBS=${JOBS:-4}
W=$(mktemp -d) ; trap 'rm -rf "$W"' EXIT
cd "$W" && cp "$ROOT"/example/* . || exit 1
python3 "$ROOT/tests/make_inputs.py" || exit 1

TAX="--taxonomy-tree nodes.dmp --name-table names.dmp"
MAP="--conversion-table ref_seqid.map"
build() { timeout 60 "$BIN/centrifuger-build" "$@" ; }
classify() { timeout 60 "$BIN/centrifuger" -x idx "$@" ; }
quant() { timeout 60 "$BIN/centrifuger-quant" "$@" ; }
# The command has to stop with an error message, not with a signal (>=128) or by the timeout (124)
fails_with() { local msg=$1 id=$BASHPID r ; shift ; "$@" > fail.$id.out 2> fail.$id.err ; r=$?
  [ $r -gt 0 ] && [ $r -lt 124 ] && grep -q "$msg" fail.$id.err ; }

# ---- index
t_threads_same_index() { build -r ref.fa $TAX $MAP -o th4 -t 4 --bmax 1000000 && cmp idx.1.cfr th4.1.cfr && cmp idx.2.cfr th4.2.cfr && cmp idx.3.cfr th4.3.cfr ; }
t_random_suffix_arrays() { ${CXX:-g++} -std=c++11 -O2 -msse4.2 -o sa_test "$ROOT/tests/suffix_array_test.cpp" -lpthread && timeout 100 ./sa_test 1000 ; }
t_small_blocks_same_index() { build -r ref.fa $TAX $MAP -o sb -t 3 --bmax 50000 --dcv 100 && cmp idx.1.cfr sb.1.cfr ; }
t_memory_limit_same_index() { build -r ref.fa $TAX $MAP -o mem -t 2 --build-mem 60M && cmp idx.1.cfr mem.1.cfr ; }
# The checkpoint files are kept after the first run, so the second one continues from about 90%
t_checkpoint_resume() { build -r ref.fa $TAX $MAP -o cp --checkpoint --bmax 100000 && cp cp.1.cfr first && build -r ref.fa $TAX $MAP -o cp --checkpoint --bmax 100000 2> cp.log &&
  grep -q "Load processed data" cp.log && cmp idx.1.cfr first && cmp idx.1.cfr cp.1.cfr ; }
t_checkpoint_of_other_input() { build -r ref.fa $TAX $MAP -o co --checkpoint --bmax 100000 && build -r two.fa $TAX $MAP -o co --checkpoint && build -r two.fa $TAX $MAP -o fresh && cmp co.1.cfr fresh.1.cfr ; }
t_checkpoint_truncated() { build -r ref.fa $TAX $MAP -o ct --checkpoint --bmax 100000 && truncate -s -3000 ct_checkpoint.2 && rm ct_checkpoint.3 && build -r ref.fa $TAX $MAP -o ct --checkpoint --bmax 100000 && cmp idx.1.cfr ct.1.cfr ; }
# Stop a build with kill -9 as soon as it has written the checkpoint file $1
build_until() { local f=$1 m p n ; shift ; m=$(stat -c %i "$f" 2>/dev/null) ; "$BIN/centrifuger-build" "$@" & p=$!
  while kill -0 $p 2>/dev/null ; do n=$(stat -c %i "$f" 2>/dev/null) ; [ -n "$n" ] && [ "$n" != "$m" ] && kill -9 $p ; sleep 0.002 ; done ; wait $p 2>/dev/null ; true ; }
t_checkpoint_of_other_block_size() { local o="-r ref.fa $TAX $MAP -o cb --checkpoint -t 1" ; build_until cb_checkpoint.3 $o --bmax 20000 && build_until cb_checkpoint.2 $o --bmax 20000 --dcv 1024 &&
  build_until cb_checkpoint.2 $o --bmax 50000 && build $o --bmax 50000 && cmp idx.1.cfr cb.1.cfr ; }
t_protein_threads_same_index() { build -r prot.fa $TAX --conversion-table prot.map --protein -o p1 && build -r prot.fa $TAX --conversion-table prot.map --protein -o p4 -t 4 --bmax 20000 && cmp p1.1.cfr p4.1.cfr ; }
t_batch_search() { build -r prot.fa $TAX --conversion-table prot.map --protein -o bsp && ${CXX:-g++} -std=c++11 -O2 -msse4.2 -w -o bs_test "$ROOT/tests/batch_search_test.cpp" -lpthread && ./bs_test idx 0 && ./bs_test bsp 1 ; }
t_example_result() { classify -1 example_1.fq -2 example_2.fq > ex.tsv && cmp ex.tsv example_class.out ; }
t_duplicate_uncategorized_names() { build -r dup.fa $TAX $MAP -o dup && [ "$("$BIN/centrifuger-inspect" -x dup --conversion-table | wc -l)" = 4 ] ; }
t_ignore_taxid_not_in_tree() { build -r two.fa $TAX --conversion-table notax.map -o ign --ignore-uncategorized-genome && [ "$("$BIN/centrifuger-inspect" -x ign --summary | cut -f1)" = NC_002942.5 ] ; }
t_tree_without_last_bar() { ( [ -n "$SANITIZED" ] || ulimit -v 8000000 ; build -r two.fa --taxonomy-tree nobar_nodes.dmp --name-table nobar_names.dmp $MAP -o nobar ) ; }
t_long_lines_in_name_table() { build -r two.fa --taxonomy-tree nodes.dmp --name-table long_names.dmp $MAP -o longn && "$BIN/centrifuger-inspect" -x longn --name-table | grep -q "last_name" ; }
t_output_checked_first() { fails_with "cannot open nodir" build -r two.fa $TAX $MAP -o nodir/x ; }
t_no_reference_file() { fails_with "cannot open the sequence file" build -r nope.fa $TAX $MAP -o nope ; }

# ---- classification
t_missing_read_file() { fails_with "cannot open the sequence file nope.fq" classify -u nope.fq ; }
t_truncated_gzip() { fails_with "truncated or corrupted" classify -u trunc.fq.gz ; }
t_truncated_fastq() { fails_with "truncated or corrupted" classify -u trunc.fq ; }
t_missing_index() { fails_with "cannot open nope.1.cfr" timeout 60 "$BIN/centrifuger" -x nope -u example_1.fq ; }
t_truncated_index() { fails_with "truncated" timeout 60 "$BIN/centrifuger" -x cut -u example_1.fq ; }
t_merge_single_end() { classify -u example_1.fq > se1 && classify -u example_1.fq --merge-readpair > se2 && cmp se1 se2 ; }
t_merge_fasta_mate() { classify -1 example_1.fq -2 example_2.fa --merge-readpair > mf && [ "$(wc -l < mf)" -gt 100 ] ; }
t_long_reads_are_written() { classify -u long.fq --cl longcl > /dev/null && zcat longcl.fq.gz | cmp - long.fq ; }
t_non_ascii_read() { classify -u odd.fq > odd.tsv && [ "$(wc -l < odd.tsv)" = 4 ] ; }
t_whitelist_crlf() { classify -u bc.fq --barcode bc.fq --barcode-whitelist wl_crlf.txt --read-format bc:0:15 > wl1 && [ "$(tail -n +2 wl1 | cut -f9 | sort -u)" = ACGTACGTACGTACGT ] ; }
t_whitelist_barcode_in_header() { classify -u bc.fq --barcode bc.fq --barcode-whitelist wl.txt --read-format bc:hd:CB:5:-1 > wl2 && [ "$(tail -n +2 wl2 | cut -f9 | sort -u)" = ACGTACGTACGTACGT ] ; }
t_barcode_frequency_in_header() { classify -u freq.fq --barcode freq.fq --barcode-whitelist wl_freq.txt --read-format bc:hd:CB:5:-1 > fr && [ "$(sed -n 2p fr | cut -f9)" = ACGTACGTTTGACCAA ] ; }
t_whitelist_long_barcode_read() { classify -u longbc.fq --barcode longbc.fq --barcode-whitelist wl.txt > wl3 && [ "$(wc -l < wl3)" = 2 ] ; }
t_segment_longer_than_read() { classify -u bc.fq --barcode bc.fq --read-format bc:-500:-1 > seg ; }

# ---- quantification
t_size_table_header() { quant -c se.tsv $TAX --size-table size.tsv > qs && [ "$(wc -l < qs)" -gt 1 ] ; }
t_nothing_classified() { quant -x idx -c unclassified.tsv > qn && [ "$(wc -l < qn)" = 1 ] ; }
t_no_classification_file() { fails_with "Need to use -c" quant -x idx ; }

run() { ( "$1" ) > "log.$1" 2>&1 && { ! grep -q "runtime error\|AddressSanitizer: \(heap\|stack\|SEGV\)" "log.$1" ; } && echo ok > "res.$1" || echo FAIL > "res.$1" ; }

build -r ref.fa $TAX $MAP -o idx > log.idx 2>&1 || { cat log.idx ; echo "cannot build the example index" ; exit 1 ; }
head -c 9000000 idx.1.cfr > cut.1.cfr ; for i in 2 3 4 ; do cp idx.$i.cfr cut.$i.cfr ; done
classify -u example_1.fq > se.tsv 2>/dev/null

T=$(declare -F | awk '$3 ~ /^t_/ {print $3}')
for t in $T ; do
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ] ; do wait -n ; done
  run $t &
done
wait
failed=0
for t in $T ; do
  r=$(cat res.$t) ; printf '%-4s %s\n' "$r" "${t#t_}"
  [ "$r" = ok ] || { failed=$((failed + 1)) ; tail -n 5 log.$t | sed 's/^/       /' ; }
done
echo "$failed failed"
[ $failed = 0 ]
