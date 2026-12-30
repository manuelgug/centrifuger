#!/bin/bash
# sanitize.sh <arm> [address|thread]: compile a version of bin/ARMS.tsv with AddressSanitizer and UBSan, or with ThreadSanitizer (default: both),
# build the example index with 4 threads and classify the example reads with 8, so that all the kinds of threads are used. Fails if there is a report or another result. About two minutes.
E=$(cd "$(dirname "$0")/.." && pwd); cd "$E"; A=$1; [ -d "src/$A" ] || { sed -n '2,3p' "$0"; exit 1; }; rc=0
for k in ${2:-address thread}; do
  f=$k; [ $k = address ] && f=address,undefined; d=work/sanitize/$A.$k; x=src/$A/example
  if [ ! -x $d/centrifuger ]; then mkdir -p $d; cp -r src/$A/*.cpp src/$A/*.hpp src/$A/*.h src/$A/Makefile src/$A/compactds $d/
    make -C $d -j4 centrifuger centrifuger-build CXXFLAGS="-g1 -O1 -msse4.2 -w -fsanitize=$f $([ $k = address ] && echo -fno-sanitize=alignment,nonnull-attribute)" LINKFLAGS="-lpthread -lz" > $d/make.log 2>&1 || { tail $d/make.log; exit 1; }; fi
  export ASAN_OPTIONS=detect_leaks=0; run(){ if [ $k = thread ]; then setarch -R "$@"; else "$@"; fi; }   # memory in use at the end is not an error
  run $d/centrifuger-build -r $x/ref.fa --taxonomy-tree $x/nodes.dmp --name-table $x/names.dmp --conversion-table $x/ref_seqid.map -o $d/idx -t 4 > /dev/null 2> $d/build.log; a=$?
  run $d/centrifuger -x $d/idx -1 $x/example_1.fq -2 $x/example_2.fq -t 8 > $d/class.tsv 2> $d/class.log; b=$?
  n=$(cat $d/build.log $d/class.log | grep -cE "runtime error|ERROR: AddressSanitizer|WARNING: ThreadSanitizer"); s=different; cmp -s $d/class.tsv $x/example_class.out && s=same
  echo "$A, $k: exit codes $a $b, $n reports, $s classification as example_class.out"; [ "$a$b$n$s" = 000same ] || rc=1; done
exit $rc
