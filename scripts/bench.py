#!/usr/bin/env python3
"""bench.py <arm> <arm> ... [--sets a,b] [--threads 1,4,8] [--repeats 3] [--what build,class] [--build-options "..."] [--gz] [--out name]
Measure whole runs, one at a time on an idle computer, in alternating order. The arms are names of bin/ARMS.tsv or revisions.
The runs are added to results/speed/<name>.tsv (default: speed); the table shows the medians. Before each run it waits until the CPU is below 60 C, if there is a sensor.
A program is paused while the CPU is over 86 C ($MAX_TEMP); the pauses are not counted."""
import argparse, os, statistics, subprocess, sys, time
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('arms', nargs='+'); p.add_argument('--sets', default='genomes,protein,strains'); p.add_argument('--threads', default='4'); p.add_argument('--repeats', type=int, default=3)
p.add_argument('--what', default='build,class'); p.add_argument('--build-options', default=''); p.add_argument('--out', default='speed'); p.add_argument('--gz', action='store_true', help='compressed reads; the runs are called class_gz'); o = p.parse_args(); A = [resolve(a) for a in o.arms]
for a in A: compile_arm(a)
if o.gz: o.what = o.what.replace('class', 'class_gz')
def cpu():
    try: return next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))
    except (OSError, StopIteration): return os.uname().machine
def compressed(args):   # the same reads as .gz, made once
    os.makedirs('work/gz', exist_ok=True); L = []
    for a in args:
        if a.startswith('data/'):
            g = 'work/gz/' + a[5:] + '.gz'
            if not os.path.exists(g): subprocess.run(f'gzip -6 -c {a} > {g}.part && mv {g}.part {g}', shell=True, check=True)
            a = g
        L.append(a)
    return L
def cool():
    for _ in range(45):
        if temperature() < 60: return
        time.sleep(2)
os.makedirs('results/speed', exist_ok=True); os.makedirs('work/bench', exist_ok=True); f = f'results/speed/{o.out}.tsv'; new = not os.path.exists(f); T = open(f, 'a'); C = cpu(); rows = []
if new: T.write('what\tset\tthreads\toptions\tarm\tseconds\tcpu_seconds\tpeak_mb\tpauses\tcomputer\n')
def run(what, s, t, arm, i):
    x = SETS[s]['index']; d = f'work/bench/{arm}.{x}'; cool()
    if what == 'build': c = [f'bin/{arm}/centrifuger-build', *build_args(x, d, t), *o.build_options.split()]
    else: c = [f'bin/{arm}/centrifuger', '-x', f'work/{ref[x]}/{x}' if ref[x] else d, *(compressed if o.gz else list)(read_args(s, SETS[s]['reads'].split(',')[0])), '-t', str(t)]
    r = measure(c, 'work/bench/out.tsv', 'work/bench/log')
    if r['exit']: sys.exit(f'{arm} {what} {s} failed: see work/bench/log')
    rows.append((what, s, t, arm, r)); T.write(f'{what}\t{s}\t{t}\t{o.build_options if what == "build" else ""}\t{arm}\t{r["wall"]}\t{r["cpu"]}\t{r["mb"]}\t{r.get("pauses", 0)}\t{C}\n'); T.flush(); print(what, s, f't={t}', arm, r['wall'], 's', r['mb'], 'MB', flush=True)
ref = {}
for w in o.what.split(','):
    for s in o.sets.split(','):
        x = SETS[s]['index']; ref[x] = next((a for a in A + list(arms()) if os.path.exists(f'work/{a}/{x}.json')), None)   # all the arms read the same index
        if w.startswith('class') and not ref[x] and not all(os.path.exists(f'work/bench/{a}.{x}.1.cfr') for a in A): sys.exit(f'no index of {x}: run eval.py first')
        for t in map(int, o.threads.split(',')):
            for i in range(o.repeats):
                for a in (A if i % 2 == 0 else A[::-1]): run(w, s, t, a, i)
print(f'\nMedians of {o.repeats} runs, {C}\n\n| | Set | Threads | ' + ' | '.join(f'{a} s | {a} MB' for a in A) + ' |\n|---|---|---|' + '---|' * (2 * len(A)))
for w, s, t in dict.fromkeys(r[:3] for r in rows):
    m = [[statistics.median(r[4][k] for r in rows if r[:4] == (w, s, t, a)) for k in ('wall', 'mb')] for a in A]
    print(f'| {w} | {s} | {t} | ' + ' | '.join(f'{x:.2f}' + (f' ({m[0][0] / x:.1f}x)' if j else '') + f' | {y:.0f}' for j, (x, y) in enumerate(m)) + ' |')
