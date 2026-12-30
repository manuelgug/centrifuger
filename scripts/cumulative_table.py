#!/usr/bin/env python3
"""cumulative_table.py <baseline> <arm> <arm> ... [--what build] [--file results/speed/speed.tsv]
Table of versions that build on each other: medians of seconds and peak memory of each one, and the change against the baseline."""
import argparse, statistics
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('arms', nargs='+'); p.add_argument('--what', default='build'); p.add_argument('--file', default='results/speed/speed.tsv'); o = p.parse_args(); R = {}
for r in table(o.file):
    if r['what'] == o.what: R.setdefault((r['set'], int(r['threads'])), {}).setdefault(r['arm'], []).append(r)
K = [k for k in sorted(R, key=lambda k: (list(SETS).index(k[0]), k[1])) if o.arms[0] in R[k]]
print('| Version | ' + ' | '.join(f'`{s}`, {t} threads' for s, t in K) + ' |\n|---|' + '---|' * len(K))
for a in o.arms:
    c = []
    for k in K:
        if a not in R[k]: c.append('not measured'); continue
        m = lambda x, f: statistics.median(float(r[f]) for r in R[k][x]); w, b, w0, b0 = m(a, 'seconds'), m(a, 'peak_mb'), m(o.arms[0], 'seconds'), m(o.arms[0], 'peak_mb')
        c.append(f'{w:.1f} s, {b:.0f} MB' + ('' if a == o.arms[0] else f' ({w0 / w:.1f}x, {100 * (b - b0) / b0:+.0f}% memory)'))
    print(f'| {a} | ' + ' | '.join(c) + ' |')
