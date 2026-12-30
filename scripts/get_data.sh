#!/bin/bash
# get_data.sh [--download-only]: make all the references and reads from public sources, then check them against setup/data.tsv.
# Existing files are kept. Needs curl, unzip and python3. Downloads about 220 MB and uses 2 GB of disk.
set -eo pipefail; E=$(cd "$(dirname "$0")/.." && pwd); cd "$E"; mkdir -p data/dl
get(){ [ -s "$2" ] || { echo "downloading $2"; curl -fsSL --retry 3 "$1" -o "$2.part" && mv "$2.part" "$2"; }; }
if [ ! -d data/dl/ncbi ]; then   # the accessions have fixed versions
  A=$(tail -n +2 setup/genomes.tsv | cut -f1 | paste -sd,)
  get "https://api.ncbi.nlm.nih.gov/datasets/v2/genome/accession/$A/download?include_annotation_type=GENOME_FASTA" data/dl/ncbi.zip
  rm -rf data/dl/ncbi.part; unzip -qo data/dl/ncbi.zip -d data/dl/ncbi.part; mv data/dl/ncbi.part data/dl/ncbi; fi
if [ ! -d data/dl/zymo ]; then
  get https://s3.amazonaws.com/zymo-files/BioPool/ZymoBIOMICS.STD.refseq.v2.zip data/dl/zymo.zip
  rm -rf data/dl/zymo.part; unzip -qo data/dl/zymo.zip -d data/dl/zymo.part; mv data/dl/zymo.part data/dl/zymo; fi
# Only the beginning of the read files is downloaded, in pieces that are kept if the server stops
for m in 1 2; do
  [ -s data/real_$m.fq ] && continue
  for i in 0 1 2 3 4; do f=data/dl/real_$m.$i
    for try in 1 2 3 4 5 6; do [ -s $f ] && break; echo "downloading $f"
      curl -fsS --speed-limit 20000 --speed-time 20 -r $((i * 16000000))-$((i * 16000000 + 15999999)) -o $f.part \
        http://ftp.sra.ebi.ac.uk/vol1/fastq/ERR298/003/ERR2984773/ERR2984773_$m.fastq.gz && mv $f.part $f || sleep 15; done
    [ -s $f ] || { echo "download incomplete: run this again to continue"; exit 1; }; done; done
[ "$1" != --download-only ] || { echo "downloads complete"; exit 0; }
for m in 1 2; do
  [ -s data/real_$m.fq ] && continue
  ( set +o pipefail; cat data/dl/real_$m.[0-4] | gzip -dc 2>/dev/null | head -n 2000000 |
      awk 'NR % 4 == 1 { print $1; next } NR % 4 == 3 { print "+"; next } { print }' > data/real_$m.fq.part )   # only the read IDs: the rest of the headers depends on the archive
  [ "$(wc -l < data/real_$m.fq.part)" = 2000000 ] && mv data/real_$m.fq.part data/real_$m.fq || { echo "not enough reads in the downloaded part"; exit 1; }; done
python3 -I scripts/make_data.py
python3 scripts/check_data.py
