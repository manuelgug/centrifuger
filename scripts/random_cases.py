#!/usr/bin/env python3
"""random_cases.py <arm before> <arm after> [--seconds 50] [--seed 1]
Build indexes of small random genomes and proteins (repeats, runs, duplicates, lengths around the block sizes) with random options, and classify random reads.
The indexes and the classifications of both versions have to be the same. The first version uses its default sorting options. If the second one has another index,
but the first one has the same with the same sorting options, then it is counted apart: the sorting of both depends on the options. Exit code 1 and the inputs in work/random/ if not."""
import argparse, filecmp, random, shutil, time
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('before'); p.add_argument('after'); p.add_argument('--seconds', type=float, default=50); p.add_argument('--seed', type=int, default=1); o = p.parse_args()
A, B = resolve(o.before), resolve(o.after); compile_arm(A); compile_arm(B); R = random.Random(o.seed); d = f'work/random/{A}.{B}.{o.seed}'; os.makedirs(d, exist_ok=True)
CODON = dict(zip('ARNDCQEGHILKMFPSTWYV', 'GCT CGT AAT GAT TGT CAA GAA GGT CAT ATT CTG AAA ATG TTT CCG AGC ACC TGG TAT GTG'.split())); COMP = str.maketrans('ACGT', 'TGCA')
def put(f, t): open(f'{d}/{f}', 'w').write(t)
put('nodes', '1\t|\t1\t|\tno rank\t|\n2\t|\t1\t|\tspecies\t|\n3\t|\t1\t|\tspecies\t|\n'); put('names', '1\t|\troot\t|\t\t|\tscientific name\t|\n')
def seq(L, ab):
    k = R.random()
    if k < .4: return ''.join(R.choice(ab) for _ in range(L))
    if k < .5: return R.choice(ab) * L
    u = ''.join(R.choice(ab) for _ in range(R.choice([2, 3, 7, 50, 333]))); s = list((u * (L // len(u) + 1))[:L])
    for _ in range(R.choice([0, 1, 3, L // 100])): s[R.randrange(L)] = R.choice(ab)
    return ''.join(s)
def read(G, protein):
    s = R.choice(G); L = R.choice([10, 30, 100, 150, 400]); i = R.randrange(max(1, len(s) - L)); x = s[i:i + L]
    if protein: x = 'ACG'[:R.randrange(3)] + ''.join(CODON[c] for c in x)
    x = ''.join(R.choice('ACGTN') if R.random() < .01 else c for c in x); return x[::-1].translate(COMP) if R.random() < .5 else x
def run(*c): return subprocess.run(['timeout', '20', *c], capture_output=True)
t = time.time(); n = same = classified = 0; bad = []; both = 0
while time.time() - t < o.seconds:
    protein = R.random() < .3; ab = 'ARNDCEQGHILKMFPSTWYV' if protein else 'ACGT'
    G = [seq(R.choice([12, 31, 32, 33, 64, 100, 1000, 4095, 4096, 5000, 20000]), ab) for _ in range(R.randint(1, 6))]; G += [R.choice(G) for _ in range(R.randint(0, 3))]
    if R.random() < .3: G.append(G[0][:-1] + R.choice(ab))
    put('ref.fa', ''.join(f'>s{i}\n{s}\n' for i, s in enumerate(G))); put('map', ''.join(f's{i}\t{2 + i % 2}\n' for i in range(len(G))))
    for m in (1, 2): put(f'{m}.fa', ''.join(f'>r{i}\n{read(G, protein)}\n' for i in range(100)))
    a = ['-r', d + '/ref.fa', '--taxonomy-tree', d + '/nodes', '--name-table', d + '/names', '--conversion-table', d + '/map', '--protein' if protein else '--no-dust']
    if R.random() < .5: a += ['--rbbwt-b', str(R.choice([1, 2, 3, 4, 8, 64, 1000]))]
    if R.random() < .5: a += ['--offrate', str(R.choice([0, 1, 3, 5]))]
    if R.random() < .3: a += ['--ftabchars', str(R.choice([1, 2, 3, 5]))]
    b = ['-t', str(R.choice([1, 2, 3])), '--bmax', str(R.choice([1000, 5000, 1 << 24])), '--dcv', str(R.choice([64, 512, 1000, 4096]))]   # they do not change the index
    x = run(f'bin/{A}/centrifuger-build', '-o', d + '/x', *a); y = run(f'bin/{B}/centrifuger-build', '-o', d + '/y', *a, *b); n += 1; why = None
    if x.returncode or y.returncode: why = f'exit codes {x.returncode} {y.returncode}' if x.returncode != y.returncode else None
    elif not all(filecmp.cmp(f'{d}/x.{i}.cfr', f'{d}/y.{i}.cfr', False) for i in (1, 2, 3)):
        run(f'bin/{A}/centrifuger-build', '-o', d + '/z', *a, *b)
        if all(filecmp.cmp(f'{d}/z.{i}.cfr', f'{d}/y.{i}.cfr', False) for i in (1, 2, 3)): both += 1; print('both versions depend on the sorting options:', a[8:], b)
        else: why = 'index'
    else:
        c = ['-x', d + '/x', '-1', d + '/1.fa', '-2', d + '/2.fa', '-t', '2', '-k', str(R.choice([1, 1, 3, 0])), '--min-hitlen', str(R.choice([8, 15, 23]))]
        u, v = (run(f'bin/{z}/centrifuger', *c) for z in (A, B)); same += 1; classified += sum(l.split(b'\t')[2] != b'0' for l in u.stdout.splitlines()[1:])
        if u.returncode != v.returncode or u.stdout != v.stdout: why = 'classification'
    if why:
        bad.append(why); shutil.copytree(d, f'{d}.bad{len(bad)}', dirs_exist_ok=True); print('DIFFERENT', why, a[8:], b)
        if len(bad) >= 5: break
print(f'{n} random indexes, {same} of them with 100 read pairs each ({classified} classified lines), {len(bad)} different, {both} where both versions depend on the sorting options'); sys.exit(bool(bad))
