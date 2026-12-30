#!/usr/bin/env python3
"""speed_table.py <arm before> <arm after> [--what build,class] [--file results/speed/speed.tsv]
Table for a pull request: medians of seconds, CPU seconds and peak memory before and after, from the runs of bench.py."""
import argparse, statistics
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('before'); p.add_argument('after'); p.add_argument('--what', default='build,class'); p.add_argument('--file', default='results/speed/speed.tsv'); o = p.parse_args()
R = {}
for r in table(o.file): R.setdefault((r['what'], r['set'], int(r['threads'])), {}).setdefault(r['arm'], []).append(r)
NAME = {'build': 'build', 'class': 'classify', 'class_gz': 'classify, `.gz` reads'}
print('| Step | Set | Threads | Seconds before | after | CPU seconds before | after | Peak MB before | after | Runs |\n|---|---|---|---|---|---|---|---|---|---|')
for (w, s, t), a in sorted(R.items(), key=lambda x: (x[0][0], list(SETS).index(x[0][1]), x[0][2])):
    if w not in o.what.split(',') or o.before not in a or o.after not in a: continue
    m = lambda arm, k: statistics.median(float(r[k]) for r in a[arm]); c = []
    for k, d in (('seconds', 2), ('cpu_seconds', 1), ('peak_mb', 0)):
        x, y = m(o.before, k), m(o.after, k); c += [f'{x:.{d}f}', f'{y:.{d}f} (' + (f'{100 * (y - x) / x:+.0f}%' if k == 'peak_mb' else f'{x / y:.1f}x') + ')']
    print(f'| {NAME[w]} | `{s}` | {t} | ' + ' | '.join(c) + f' | {min(len(a[o.before]), len(a[o.after]))} |')
