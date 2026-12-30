#!/usr/bin/env python3
"""compare_taxa.py <arm before> <arm after> [--sets a,b]: compare the taxonomic results of two versions, after eval.py was run for both.
Reads: how many have the same set of taxonomy IDs and sequences, and the same scores. For the simulated reads also how many are in the right species.
Profiles: centrifuger-quant of each version on its own classification. The abundances are compared by taxon, and the number of reads of each species with the simulated one (half of the sum of the differences, so unclassified reads count too).
The report goes to results/reports/taxa_<after>_vs_<before>.md. Exit code 1 if anything is different."""
import argparse
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('before'); p.add_argument('after'); p.add_argument('--sets'); o = p.parse_args(); A = (resolve(o.before), resolve(o.after))
def reads(f):
    d = {}
    with open(f) as h:
        next(h)
        for l in h: c = l.rstrip('\n').split('\t'); d.setdefault(c[0], []).append(tuple(c[1:]))
    return d
def nodes(index):
    P, N = {}, {}
    for l in open(f'data/{index}.nodes'): c = l.split('\t|\t'); P[c[0]] = (c[1], c[2].rstrip('\t|\n'))
    for l in open(f'data/{index}.names'): c = l.split('\t|\t'); N[c[0]] = c[1]
    return P, N
def species(t, P):
    while t in P and P[t][1] != 'species' and P[t][0] != t: t = P[t][0]
    return t if t in P and P[t][1] == 'species' else None
def profile(arm, index, tsv):
    out = tsv[:-4] + '.quant'; r = measure([f'bin/{arm}/centrifuger-quant', '-x', f'work/{arm}/{index}', '-c', tsv], out, out + '.log')
    if r['exit']: sys.exit(f'centrifuger-quant of {arm} failed, see {out}.log')
    return {r['taxID']: r for r in table(out)}
L = [f'# Taxonomic results of {A[1]} against {A[0]}', '', '| Set | Reads, options | Reads | Same taxa and sequences | Same scores too | Right species before → after | Taxa in the profile | Largest difference in abundance | Difference of the species profile to the simulated one, before → after |', '|---|---|---|---|---|---|---|---|---|']; bad = 0; real = []
for s in (o.sets.split(',') if o.sets else SETS):
    i = SETS[s]['index']; P, N = nodes(i)
    for k in SETS[s]['reads'].split(','):
        for x in options(s, k):
            F = [f'work/{a}/{s}.{k}.{x}.tsv' for a in A]
            if not all(map(os.path.exists, F)): sys.exit(f'{F} missing: run eval.py for both versions first')
            u, v = map(reads, F); assert u.keys() == v.keys(); n = len(u)
            taxa = sum(sorted(r[:2] for r in u[q]) == sorted(r[:2] for r in v[q]) for q in u); full = sum(sorted(u[q]) == sorted(v[q]) for q in u)
            right = err = ['', '']; Q = [profile(a, i, f) for a, f in zip(A, F)]
            if k != 'real':
                truth = {}
                for q in u: truth[t] = truth.get(t := species(q.rsplit('_', 1)[1], P), 0) + 1
                truth.pop(None, None); m = sum(truth.values()); right, err = [], []
                for d, z in zip((u, v), Q):
                    right.append(f'{100 * sum(q.rsplit("_", 1)[1] != "0" and {species(r[1], P) for r in d[q]} == {species(q.rsplit("_", 1)[1], P)} for q in d) / m:.3f}%')
                    got = {t: float(z[t]['numReads']) if t in z else 0 for t in truth}; err.append(f'{50 * sum(abs(got[t] - truth[t]) for t in truth) / m:.3f}%')
            diff = max((abs(float(Q[0].get(t, {}).get('abundance', 0)) - float(Q[1].get(t, {}).get('abundance', 0))) for t in Q[0].keys() | Q[1].keys()), default=0); same = Q[0] == Q[1]
            bad += full != n or not same
            show = lambda y: y[0] if y[0] == y[1] else f'{y[0]} → {y[1]}'
            L.append(f'| {s} | {k} {x} | {n:,} | {"all" if taxa == n else f"{taxa:,}"} | {"all" if full == n else f"{full:,}"} | {show(right)} | {len(Q[0])}{"" if len(Q[0]) == len(Q[1]) else f" → {len(Q[1])}"} | {"none" if same else f"{diff:.6f}"} | {show(err)} |')
            if k == 'real': real = [(N[t], *(z[t]['numReads'] if t in z else '0' for z in Q), *(f'{100 * float(z[t]["abundance"]):.2f}%' if t in z else '0' for z in Q)) for t in sorted(Q[0], key=lambda t: -float(Q[0][t]['abundance'])) if P.get(t, ('', ''))[1] == 'species']
if real: L += ['', '## Species in the real reads (ZymoBIOMICS mock)', '', '| Species | Reads before | after | Abundance before | after |', '|---|---|---|---|---|'] + ['| ' + ' | '.join(r) + ' |' for r in real]
f = f'results/reports/taxa_{A[1]}_vs_{A[0]}.md'; open(f, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L)); print('\nreport:', f, '\nall the same' if not bad else f'\n{bad} DIFFERENT'); sys.exit(bool(bad))
