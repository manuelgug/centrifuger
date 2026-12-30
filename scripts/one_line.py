#!/usr/bin/env python3
"""one_line.py build|class: one line with the medians of upstream pull request #118 against master, for the texts of the pull requests"""
import statistics, sys
from common import *
R = {}
for r in table('results/speed/speed.tsv'):
    if r['what'] == sys.argv[1] and r['threads'] == '4': R.setdefault((r['set'], r['arm']), []).append(float(r['seconds']))
print(', '.join(f'{statistics.median(R[s, "pr118"]):.1f} s instead of {statistics.median(R[s, "master"]):.1f} s (`{s}`)' for s in SETS if (s, 'pr118') in R))
