"""Compare two traversal rules and two filter states in the same executable."""
from pathlib import Path
import csv
import os
import subprocess
from compare import ROOT, OUT, command, inspect_gcode

os.environ['CURA_ENGINE_SEARCH_PATH'] = str(ROOT / 'definitions')
os.environ['OMP_NUM_THREADS'] = '1'
focus = {'grid', 'washer', 'countersink', 'web'}
unstable = []
with (OUT / 'order.csv').open('w', newline='') as report:
    w = csv.writer(report)
    w.writerow(['model','order','filter','trial','hash','layers','commands'])
    for model in sorted((ROOT / 'models').glob('*.stl')):
        count = 16 if model.stem in focus else 3
        digests = {}
        for i in range(count):
            for order in (['native','stable'] if model.stem in focus else ['stable']):
                for mode in ('01' if i % 2 == 0 else '10'):
                    path = OUT / f'{model.stem}-{order}{mode}-{i}.gcode'
                    env = dict(os.environ, FILTER_TRACE=mode)
                    if order == 'stable':
                        env['STABLE_START'] = '1'
                    proc = subprocess.run(command('probe',model,path),env=env,text=True,
                                          capture_output=True,timeout=90)
                    if proc.returncode or '[error]' in proc.stderr + proc.stdout:
                        raise RuntimeError((path,proc.stderr[-1200:]))
                    result = inspect_gcode(path)
                    w.writerow([model.stem,order,mode,i,*result])
                    seen = digests.setdefault((order,mode),set())
                    if result[0] in seen:
                        path.unlink()
                    seen.add(result[0])
        report.flush()
        print('ORDER',model.stem,{k:len(v) for k,v in digests.items()},
              'same',digests['stable','0']==digests['stable','1'])
        for mode in '01':
            if len(digests['stable',mode]) != 1:
                unstable.append((model.stem,mode))
if unstable:
    raise SystemExit(f'Ordered traversal still varies: {unstable}')
