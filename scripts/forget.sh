#!/bin/bash
# forget.sh <arm>...: remove versions from bin/ARMS.tsv with their programs, indexes and results, to evaluate another commit with the same name.
# The measurements in results/speed/speed.tsv stay.
E=$(cd "$(dirname "$0")/.." && pwd); cd "$E" || exit 1; [ $# -gt 0 ] || { sed -n '2,3p' "$0"; exit 1; }
for a; do
  cut -f1 bin/ARMS.tsv | tail -n +2 | grep -qxF -- "$a" || { echo "no version $a in bin/ARMS.tsv"; exit 1; }
  awk -F'\t' -v a="$a" '$1 != a' bin/ARMS.tsv > bin/ARMS.new && mv bin/ARMS.new bin/ARMS.tsv
  rm -rf "bin/$a" "src/$a" "work/$a" "results/arms/$a" "work/sanitize/$a.address" "work/sanitize/$a.thread"; echo "forgot $a"
done
