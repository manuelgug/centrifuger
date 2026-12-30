"""check_data.py [--write] [set ...]: compare the files in data/ with the checksums of setup/data.tsv"""
import os, sys
from common import *
a = sys.argv[1:]; write = '--write' in a; sets = [x for x in a if x != '--write'] or list(SETS)
files = sorted({f for s in sets for f in data_files(s)}); miss = [f for f in files if not os.path.exists(f)]
if miss: sys.exit('missing: ' + ' '.join(miss) + '\nrun scripts/get_data.sh')
if write: open('setup/data.tsv', 'w').write('file\tmd5\n' + ''.join(f'{f}\t{digest(f, "md5")}\n' for f in files))
want = {r['file']: r['md5'] for r in table('setup/data.tsv')}; bad = [f for f in files if digest(f, 'md5') != want.get(f)]
if bad: sys.exit('different from setup/data.tsv: ' + ' '.join(bad))
print(len(files), 'data files ok')
