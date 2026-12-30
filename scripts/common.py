"""common.py: paths, tables, commands and measurements shared by the scripts"""
import glob, hashlib, json, os, signal, subprocess, sys, threading, time
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(E)
REPO = os.environ.get('CENTRIFUGER_REPO', E + '/../centrifuger'); URL = 'https://github.com/manuelgug/centrifuger'; UPSTREAM = 'https://github.com/mourisl/centrifuger'

def table(path):
    rows = [l.split('\t') for l in open(path).read().splitlines()]; return [dict(zip(rows[0], r + [''] * len(rows[0]))) for r in rows[1:]]
SETS = {r['set']: r for r in table('setup/sets.tsv')}
# read files of each kind. sim reads of protein are the ones of genomes
READS = {('genomes', 'sim'): 'genomes.sim', ('genomes', 'long'): 'genomes.long', ('protein', 'sim'): 'genomes.sim', ('strains', 'sim'): 'strains.sim', ('real', 'real'): 'real'}
# the option sets for classification
OPTIONS = {'default': '', 'k5': '-k 5', 'nodust': '--no-dust', 'merge': '--merge-readpair'}
def options(s, kind): return ['default', 'k5'] if s == 'protein' else ['default'] if s in ('strains', 'real') else ['default', 'k5', 'nodust'] + (['merge'] if kind == 'sim' else [])
def read_args(s, kind):
    p = 'data/' + READS[s, kind]; return ['-1', p + '_1.fq', '-2', p + '_2.fq'] if os.path.exists(p + '_2.fq') else ['-u', p + '_1.fq']
def build_args(index, out, threads):
    x = next(r['build'] for r in SETS.values() if r['index'] == index).split(); d = 'data/' + index
    return ['-r', d + '.fa', '--taxonomy-tree', d + '.nodes', '--name-table', d + '.names', '--conversion-table', d + '.map', '-o', out, '-t', str(threads)] + x
def data_files(s):
    r = SETS[s]; f = [f'data/{r["index"]}.{x}' for x in ('fa', 'map', 'nodes', 'names')]
    for k in r['reads'].split(','): f += [a for a in read_args(s, k) if a.startswith('data/')]
    return f

def digest(path, h='sha256'):
    m = hashlib.new(h)
    with open(path, 'rb') as f:
        while b := f.read(1 << 22): m.update(b)
    return m.hexdigest()

def temperature():
    """CPU temperature, 0 without a sensor"""
    t = [0]
    for h in glob.glob('/sys/class/hwmon/hwmon*'):
        try:
            if open(h + '/name').read().strip() in ('coretemp', 'k10temp'): t.append(int(open(h + '/temp1_input').read()) / 1000)
        except (OSError, ValueError): pass
    return max(t)
HOT = float(os.environ.get('MAX_TEMP', 86))   # pause the measured program at this temperature, until it is 20 degrees less

def measure(cmd, out, err, longest_pause=120):
    """Run a command: exit code, seconds, CPU seconds and peak memory in MB of the process.
    When the CPU is too hot the program is paused. The pauses are not part of the seconds, their number is in 'pauses'."""
    with open(out, 'wb') as o, open(err, 'wb') as e:
        t = time.time(); p = subprocess.Popen(cmd, stdout=o, stderr=e); paused = 0; n = 0; done = threading.Event()
        def watch():
            nonlocal paused, n
            while not done.wait(1):
                if temperature() < HOT: continue
                a = time.time(); os.kill(p.pid, signal.SIGSTOP); n += 1
                while temperature() > HOT - 20 and time.time() - a < longest_pause: time.sleep(1)
                os.kill(p.pid, signal.SIGCONT); paused += time.time() - a
        w = threading.Thread(target=watch); w.start()
        try: os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOWAIT); end = time.time()   # it keeps its process ID until wait4
        except BaseException: p.kill(); raise
        finally: done.set(); w.join()
        _, st, ru = os.wait4(p.pid, 0); p.returncode = os.waitstatus_to_exitcode(st)
    r = {'exit': p.returncode, 'wall': round(end - t - paused, 2), 'cpu': round(ru.ru_utime + ru.ru_stime, 2), 'mb': round(ru.ru_maxrss / 1024 / (1024 if sys.platform == 'darwin' else 1))}
    return dict(r, pauses=n) if n else r

def git(*a, ok=False):
    r = subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True)
    if r.returncode and not ok: sys.exit(f'git {" ".join(a)}: {r.stderr.strip()}')
    return r.stdout.strip() if r.returncode == 0 else None

def arms(): return {r['arm']: r for r in table('bin/ARMS.tsv')}
def resolve(rev, name=None):
    """The arm for a name of bin/ARMS.tsv or a git revision. A new revision gets a line in the table"""
    A = arms()
    if not os.path.isdir(REPO): subprocess.run(['git', 'clone', '-q', URL, REPO], check=True)
    def find(r): return git('rev-parse', '-q', '--verify', r + '^{commit}', ok=True) or git('rev-parse', '-q', '--verify', f'origin/{r}^{{commit}}', ok=True)
    want = A[rev]['commit'] if rev in A else rev; sha = find(want)
    if not sha:
        git('fetch', '-q', '--all', ok=True); git('fetch', '-q', UPSTREAM, 'master', '+refs/pull/*/head:refs/remotes/upstream_pull/*', ok=True); sha = find(want)
    if not sha: sys.exit(f'revision {rev} not found in {REPO}')
    if rev in A: return rev
    for a, r in A.items():
        if sha.startswith(r['commit']) and name in (None, a): return a
    name = name or 'r_' + sha[:10]
    if name in A: sys.exit(f'{name} is already commit {A[name]["commit"]}; use another --name')
    open('bin/ARMS.tsv', 'a').write(f'{name}\t{sha[:10]}\t{git("log", "-1", "--format=%s", sha)}\n'); return name

def compile_arm(arm):
    """Source in src/<arm>, programs in bin/<arm>"""
    if os.path.exists(f'bin/{arm}/centrifuger'): return
    os.makedirs('src/' + arm, exist_ok=True); os.makedirs('bin/' + arm, exist_ok=True)
    subprocess.run(f'git -C "{REPO}" archive {arms()[arm]["commit"]} | tar x -C src/{arm}', shell=True, check=True)
    r = subprocess.run(['make', '-C', 'src/' + arm, '-j4'], capture_output=True, text=True)
    if r.returncode: sys.exit(f'build of {arm} failed:\n' + '\n'.join([l for l in r.stderr.splitlines() if 'error' in l.lower() or '***' in l][:20]))
    for p in ('centrifuger-build', 'centrifuger-inspect', 'centrifuger-quant', 'centrifuger'): os.link(f'src/{arm}/{p}', f'bin/{arm}/{p}')
    print('compiled', arm)
