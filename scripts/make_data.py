"""make_data.py: make the references, taxonomies and simulated reads in data/ from the downloaded genomes.
The seeds are fixed and only random() of python is used, so every computer makes the same files."""
import glob, os, random, sys
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(E + '/data')
COMP = bytes.maketrans(b'ACGTN', b'TGCAN'); BASES = b'ACGT'

def fasta(path):
    for rec in open(path).read().split('>')[1:]:
        h, _, s = rec.partition('\n'); yield h.split()[0], s.replace('\n', '').upper().encode()

def genomes():   # name, species, [(sequence id, sequence)]
    for l in open('../setup/genomes.tsv').read().splitlines()[1:]:
        a, sp = l.split('\t'); yield a, sp, list(fasta(glob.glob(f'dl/ncbi/ncbi_dataset/data/{a}/*.fna')[0]))
    for f in sorted(glob.glob('dl/zymo/*/Genomes/*.fasta')):
        n = os.path.basename(f).split('_'); yield 'zymo_' + n[0], ' '.join(n[:2]), [(f'zymo_{n[0]}.{i}', s) for i, (_, s) in enumerate(fasta(f))]

def done(name): return all(os.path.exists(f'{name}.{x}') for x in ('fa', 'map', 'nodes', 'names'))

class Reference:   # root -> species -> genome
    def __init__(s, name): s.name = name; s.fa = open(name + '.fa.part', 'wb'); s.map = open(name + '.map', 'w'); s.species = {}; s.genomes = []
    def add(s, genome, species, seqs):
        s.species.setdefault(species, 1000 + len(s.species)); t = 100000 + len(s.genomes); s.genomes.append((genome, species))
        for i, q in seqs: s.fa.write(b'>%s\n%s\n' % (i.encode(), q)); s.map.write(f'{i}\t{t}\n')
    def close(s):
        with open(s.name + '.nodes', 'w') as n, open(s.name + '.names', 'w') as m:
            def node(t, p, r, x): n.write(f'{t}\t|\t{p}\t|\t{r}\t|\n'); m.write(f'{t}\t|\t{x}\t|\t\t|\tscientific name\t|\n')
            node(1, 1, 'no rank', 'root')
            for x, t in s.species.items(): node(t, 1, 'species', x)
            for i, (g, x) in enumerate(s.genomes): node(100000 + i, s.species[x], 'strain', g)
        s.fa.close(); s.map.close(); os.rename(s.name + '.fa.part', s.name + '.fa')

def mutate(R, seq, rate):
    a = bytearray(seq); n = len(a); r = R.random
    for _ in range(int(n * rate)): a[int(r() * n)] = BASES[int(r() * 4)]
    return bytes(a)

def simulate(out, ref, n, length, insert, error, seed):   # length: (min, max). insert: 0 for single reads
    if os.path.exists(out + '_1.fq'): return
    R = random.Random(seed); r = R.random; tax = dict(l.split() for l in open(ref + '.map')); seqs = [(i, s) for i, s in fasta(ref + '.fa') if len(s) > 20000]
    cum, t = [], 0
    for _, s in seqs: t += len(s); cum.append(t)
    import bisect
    files = [open(f'{out}_{m}.fq.part', 'wb') for m in ((1, 2) if insert else (1,))]
    for k in range(n):
        i, s = seqs[bisect.bisect_right(cum, int(r() * t))]; L = length[0] + int(r() * (length[1] - length[0] + 1)); span = max(insert, L)
        p = int(r() * (len(s) - span)); x = s[p:p + span]; name = tax[i]
        if r() < .05: x = bytes(BASES[int(r() * 4)] for _ in range(span)); name = '0'   # not from the references
        x = mutate(R, x, error)
        if r() < .5: x = x[::-1].translate(COMP)
        reads = (x[:L], x[-L:][::-1].translate(COMP)) if insert else (x[:L],)
        for f, q in zip(files, reads): f.write(b'@%d_%s\n%s\n+\n%s\n' % (k, name.encode(), q, b'I' * len(q)))
    for f in files: f.close(); os.rename(f.name, f.name[:-5])
    print('made', out)

AA = {}
for i in range(64): AA[bytes((b'TCAG'[i // 16], b'TCAG'[i // 4 % 4], b'TCAG'[i % 4]))] = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'[i]
def orfs(seq):   # from M to stop, at least 100 amino acids, in the six frames
    for st in (seq, seq[::-1].translate(COMP)):
        for f in range(3):
            for o in ''.join([AA.get(st[i:i + 3], 'X') for i in range(f, len(st) - 2, 3)]).split('*'):
                m = o.find('M')
                if m >= 0 and len(o) - m >= 100: yield o[m:].encode()

G = None if all(map(done, ('genomes', 'protein', 'strains'))) else list(genomes())
if not done('genomes'):
    d = Reference('genomes')
    for g in G: d.add(*g)
    d.close(); print('made genomes')
if not done('protein'):
    d = Reference('protein'); n = 0
    for g, sp, seqs in G:   # the same genome numbers as in genomes, the yeasts have no sequences
        out = []
        for _, s in seqs if sp.split()[0] not in ('Cryptococcus', 'Saccharomyces') else []:
            for o in orfs(s): out.append((f'P{n}', o)); n += 1
        d.add(g, sp, out)
    d.close(); print('made protein')
if not done('strains'):
    d = Reference('strains'); R = random.Random(1); size = 0
    for g, sp, seqs in G: d.add(g, sp, seqs); size += sum(len(s) for _, s in seqs)
    k = 0
    while size < 600e6:
        g, sp, seqs = G[k % len(G)]; rate = (.001, .005, .01, .03, .1)[(k // len(G) + k) % 5]; k += 1
        d.add(f'{g}_v{k}', sp, [(f'{i}_v{k}', mutate(R, s, rate)) for i, s in seqs]); size += sum(len(s) for _, s in seqs)
    d.close(); print('made strains')
simulate('genomes.sim', 'genomes', 200000, (150, 150), 350, .01, 2)
simulate('genomes.long', 'genomes', 3000, (2000, 10000), 0, .05, 3)
simulate('strains.sim', 'strains', 300000, (150, 150), 350, .01, 4)
