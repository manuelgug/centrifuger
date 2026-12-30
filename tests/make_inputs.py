# Writes the inputs of run_tests.sh to the current folder, from the example data
import gzip
import random

random.seed(1)
seqs = {}
for l in open('ref.fa'):
    if l[0] == '>':
        name = l[1:].split()[0]
        seqs[name] = []
    else:
        seqs[name].append(l.strip())
seqs = {k: ''.join(v) for k, v in seqs.items()}
a, b = seqs['NC_002942.5'], seqs['NC_006368.1']

def write(name, text):
    with open(name, 'w', encoding='latin-1') as f:
        f.write(text)

def fastq(name, seq, comment=''):
    return '@%s%s\n%s\n+\n%s\n' % (name, comment, seq, 'I' * len(seq))

write('two.fa', '>NC_002942.5\n%s\n>NC_006368.1\n%s\n' % (a[:50000], b[:50000]))
# zz is not in the conversion table and is there three times
write('dup.fa', ''.join('>%s\n%s\n' % (n, a[i:i + 3000]) for n, i in
                        (('NC_002942.5', 0), ('zz', 9000), ('zz', 20000), ('zz', 40000), ('yy', 60000))))
write('notax.map', 'NC_002942.5\t272624\nNC_006368.1\t99999999\n')
write('nobar_nodes.dmp', '1\t|\t1\t|\tno rank\n272624\t|\t1\t|\tspecies\n297246\t|\t1\t|\tspecies\n')
write('nobar_names.dmp', '1\t|\troot\t|\t\t|\tscientific name\n272624\t|\tLegionella\tscientific name\n')
write('long_names.dmp', '1\t|\troot\t|\t\t|\tscientific name\t|\n272624\t|\t%s\t|\t\t|\tsynonym\t|\n'
      '297246\t|\tlast name\t|\t\t|\tscientific name\t|\n' % ('x' * 5000))

fq = open('example_1.fq').read()
gz = gzip.compress(fq.encode())
open('trunc.fq.gz', 'wb').write(gz[:len(gz) // 2])
write('trunc.fq', fq[:len(fq) - 40])
lines = open('example_2.fq').read().split('\n')
write('example_2.fa', ''.join('>%s\n%s\n' % (lines[i][1:], lines[i + 1]) for i in range(0, len(lines) - 1, 4)))
write('long.fq', ''.join(fastq('L%d' % i, a[100000 * i:100000 * i + 12000]) for i in range(1, 6)))
write('odd.fq', fastq('lower', a[1000:1100].lower()) + fastq('latin1', a[1000:1050] + '\xe9\xff' + a[1050:1100]) +
      fastq('empty', ''))
bc = 'ACGTACGTACGTACGT'
write('bc.fq', ''.join(fastq('r%d' % i, bc + a[5000 * i:5000 * i + 100], ' CB:Z:' + bc) for i in range(5)))
# The first barcode has an error, and is one letter from both barcodes of the whitelist. The second of the whitelist is rare.
common, rare, error = 'ACGTACGTTTGACCAA', 'ACGGACGTTTGACCAA', 'ACGCACGTTTGACCAA'
write('freq.fq', ''.join(fastq('r%d' % i, a[5000 * i:5000 * i + 100], ' CB:Z:' + b) for i, b in enumerate([error, rare] + [common] * 8)))
write('wl_freq.txt', common + '\n' + rare + '\n')
write('longbc.fq', fastq('r', bc * 25))
write('wl.txt', bc + '\nACGTACGTACGTAAAA\n')
write('wl_crlf.txt', bc + '\r\nACGTACGTACGTAAAA\r\n')
write('size.tsv', 'taxid\tlength\n272624\t3400000\n297246\t3500000\n')
write('unclassified.tsv', 'readID\tseqID\ttaxID\tscore\t2ndBestScore\thitLength\tqueryLength\tnumMatches\n'
      'r\tunclassified\t0\t0\t0\t0\t100\t1\n')

prot = [''.join(random.choice('ARNDCEQGHILKMFPSTWYV') for _ in range(random.randint(50, 600))) for i in range(300)]
prot += [p[20:] for p in prot[:100]]
write('prot.fa', ''.join('>p%d\n%s\n' % (i, p) for i, p in enumerate(prot)))
write('prot.map', ''.join('p%d\t%s\n' % (i, ('272624', '297246')[i % 2]) for i in range(len(prot))))
