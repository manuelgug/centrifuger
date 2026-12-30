#!/usr/bin/env python3
"""eval.py <revision> [options]: compile a Centrifuger revision, build the indexes, classify the reads, and compare with a baseline.
  --quick          2 of the 4 sets, a first look (about a minute per version)
  --against <arm>  baseline, a name of bin/ARMS.tsv (default: master)
  --name <name>    name of the revision (default: r_<commit>). A name always means one commit
  --expect-same    fail unless the indexes and classifications are the same as those of the baseline: for speedups and refactors
  --tests-from <v> use the regression tests of another version, for branches that do not have them. Then only new failures count for --expect-same
  --bench          afterwards also measure the speed with repeats (scripts/bench.py; needs an idle computer)
  --threads <n>    default 4
The repository is ../centrifuger, or $CENTRIFUGER_REPO (cloned if missing). Only what is missing is run, so an interrupted run can be repeated.
The scores go to results/arms/<arm>/<set>.json and the report to results/reports/<new>_vs_<baseline>.md."""
import argparse, hashlib, json, os, subprocess, sys
from common import *
p = argparse.ArgumentParser(usage=__doc__); p.add_argument('rev'); p.add_argument('--quick', action='store_true'); p.add_argument('--against', default='master'); p.add_argument('--name')
p.add_argument('--expect-same', action='store_true'); p.add_argument('--bench', action='store_true'); p.add_argument('--threads', type=int, default=4); p.add_argument('--tests-from'); o = p.parse_args()
base, new = resolve(o.against), resolve(o.rev, o.name); tester = resolve(o.tests_from) if o.tests_from else new; sets = [s for s, r in SETS.items() if r['tier'] == 'quick' or not o.quick]
VERSION = 1   # raise it when the scoring changes
MD5 = {r['file']: r['md5'] for r in table('setup/data.tsv')}
def key(s): return hashlib.sha1(json.dumps([VERSION, SETS[s]['build'], [(k, options(s, k)) for k in SETS[s]['reads'].split(',')], OPTIONS, [MD5.get(f) for f in data_files(s)]]).encode()).hexdigest()[:12]

def accuracy(path, index):
    """Share of the simulated reads with the right species and genome. The read name has the taxonomy ID of its genome, or 0"""
    parent = {l.split('\t|\t')[0]: l.split('\t|\t')[1] for l in open(f'data/{index}.nodes')}; seen = {}
    with open(path) as f:
        next(f)
        for l in f:
            c = l.split('\t', 3); seen.setdefault(c[0], set()).add(c[2])
    n = sp = ge = un = fp = neg = 0
    for r, t in seen.items():
        x = r.rsplit('_', 1)[1]
        if x == '0': neg += 1; fp += t != {'0'}; continue
        n += 1; un += t == {'0'}; ge += t == {x}; sp += all(i == x or i == parent[x] or parent.get(i) == parent[x] for i in t)
    return {'reads': n, 'species %': round(100 * sp / n, 3), 'genome %': round(100 * ge / n, 3), 'unclassified %': round(100 * un / n, 3), 'random reads classified %': round(100 * fp / max(neg, 1), 3)}

def index_of(arm, index):
    d = f'work/{arm}'; os.makedirs(d, exist_ok=True); m = f'{d}/{index}.json'
    if not os.path.exists(m):
        r = measure([f'bin/{arm}/centrifuger-build', *build_args(index, f'{d}/{index}', o.threads)], os.devnull, f'{d}/{index}.log')
        if r['exit'] == 0: r['sha'] = [digest(f'{d}/{index}.{i}.cfr') for i in (1, 2, 3)]
        json.dump(r, open(m, 'w'))
        if r['exit']: os.remove(m); sys.exit(f'{arm}: building {index} failed, see {d}/{index}.log')
        print(f'{arm}: built {index}, {r["wall"]} s, {r["mb"]} MB', flush=True)
    return json.load(open(m))

def score(arm, s):
    f = f'results/arms/{arm}/{s}.json'
    if os.path.exists(f) and json.load(open(f))['key'] == key(s): return
    compile_arm(arm); i = SETS[s]['index']; res = {'key': key(s), 'threads': o.threads, 'index': index_of(arm, i), 'class': {}}
    for k in SETS[s]['reads'].split(','):
        for x in options(s, k):
            out = f'work/{arm}/{s}.{k}.{x}.tsv'
            r = measure([f'bin/{arm}/centrifuger', '-x', f'work/{arm}/{i}', *read_args(s, k), '-t', str(o.threads), *OPTIONS[x].split()], out, out + '.log')
            if r['exit']: sys.exit(f'{arm}: classification failed, see {out}.log')
            r['sha'] = digest(out)
            if k != 'real': r['accuracy'] = accuracy(out, i)
            else:
                with open(out) as h: t = [l.split('\t', 3)[2] for l in h][1:]
                r['accuracy'] = {'reads': len(t), 'unclassified %': round(100 * t.count('0') / len(t), 3)}
            res['class'][f'{k} {x}'] = r
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(res, open(f, 'w'), indent=1); print(f'{arm}: scored {s}', flush=True)

def tests(arm):
    """The failed regression tests of the new revision, with the programs of an arm. The results are kept, because the endless loops of old versions take a minute"""
    t = f'src/{tester}/tests/run_tests.sh'; compile_arm(tester)
    if not os.path.exists(t): return None
    h = hashlib.sha1(''.join(digest(f'src/{tester}/tests/{x}') for x in sorted(os.listdir(f'src/{tester}/tests')) if x.endswith(('.sh', '.py', '.cpp'))).encode()).hexdigest()[:12]
    f = f'results/arms/{arm}/tests.json'; r = json.load(open(f)) if os.path.exists(f) else {}
    if h not in r:
        compile_arm(arm); out = subprocess.run([t, f'bin/{arm}'], capture_output=True, text=True).stdout.splitlines()
        if not out or not out[-1].endswith(' failed'): sys.exit(f'the tests of {tester} did not finish with {arm}')
        r[h] = [l.split()[1] for l in out if l.startswith('FAIL')]; os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(r, open(f, 'w'), indent=1)
    return r[h]

if any(not os.path.exists(f'results/arms/{a}/{s}.json') or json.load(open(f'results/arms/{a}/{s}.json'))['key'] != key(s) for a in (base, new) for s in sets):
    subprocess.run([sys.executable, 'scripts/check_data.py', *sets], check=True)
for s in sets:
    for a in (base, new): score(a, s)

A = arms(); L = [f'# {new} against {base}', '', f'`{new}`: {A[new]["commit"]}, {A[new]["description"]}  ', f'`{base}`: {A[base]["commit"]}, {A[base]["description"]}', '']; diff = []
T = {a: tests(a) for a in (base, new)}
if T[new] is not None:
    L += ['## Regression tests', f'From `{tester}`, run with the programs of both versions.', '']
    for a in (base, new): L += [f'- `{a}`: {len(T[a])} failed' + (': ' + ', '.join(T[a]) if T[a] else '')]
    fixed = [t for t in T[base] if t not in T[new]]; L += [f'- fixed by `{new}`: {len(fixed)}' + (': ' + ', '.join(fixed) if fixed else ''), '']
L += ['## Index', '', '| Set | Files | Seconds | CPU seconds | Peak MB |', '|---|---|---|---|---|']; seen = set(); R = {(a, s): json.load(open(f'results/arms/{a}/{s}.json')) for a in (base, new) for s in sets}
def pair(x, y, k): return f'{x[k]} → {y[k]}'
for s in sets:
    if SETS[s]['index'] in seen: continue
    seen.add(SETS[s]['index']); x, y = R[base, s]['index'], R[new, s]['index']; same = x['sha'] == y['sha']; diff += [] if same else ['index ' + s]
    L += [f'| {s} | {"same" if same else "DIFFERENT"} | {pair(x, y, "wall")} | {pair(x, y, "cpu")} | {pair(x, y, "mb")} |']
L += ['', '## Classification', '', '| Set | Reads, options | Output | Seconds | Species % | Genome % | Unclassified % | Random reads classified % |', '|---|---|---|---|---|---|---|---|']
for s in sets:
    for c in R[new, s]['class']:
        x, y = R[base, s]['class'][c], R[new, s]['class'][c]; same = x['sha'] == y['sha']; diff += [] if same else [f'{s} {c}']
        acc = [(lambda u, v: '' if v is None else str(v) if u == v else f'{u} → {v}')(x['accuracy'].get(k), y['accuracy'].get(k)) for k in ('species %', 'genome %', 'unclassified %', 'random reads classified %')]
        L += [f'| {s} | {c} | {"same" if same else "DIFFERENT"} | {pair(x, y, "wall")} | ' + ' | '.join(acc) + ' |']
L += ['', 'Seconds and memory are from one run each, so they are only a first idea. `scripts/bench.py` measures the speed.']
os.makedirs('results/reports', exist_ok=True); f = f'results/reports/{new}_vs_{base}.md'; open(f, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L)); print('\nreport:', f)
failed = [t for t in T[new] or [] if not o.tests_from or t not in T[base]]; bad = o.expect_same and (diff or failed)
if o.expect_same: print('EXPECT-SAME:', 'FAILED, ' + ', '.join(diff + [f'test {t}' for t in failed]) if bad else 'ok')
if o.bench: subprocess.run([sys.executable, 'scripts/bench.py', base, new], check=True)
sys.exit(1 if bad else 0)
