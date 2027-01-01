"""Isolate the effect of changing central flags inside a single diagnostic binary."""
from collections import Counter
import csv
import os
import re
import subprocess
from compare import ROOT, OUT, inspect_gcode, command

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["CURA_ENGINE_SEARCH_PATH"] = str(ROOT / "definitions")
special = {"grid", "web", "washer", "countersink"}
with (OUT / "diagnosis.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model", "mode", "trial", "hash", "layers", "commands", "chains", "material_m"])
    for model in sorted((ROOT / "models").glob("*.stl")):
        focus = model.stem in special
        modes = "01TD5AWS" if focus else "T"
        results = {m: Counter() for m in modes}
        for trial in range(12 if focus else 1):
            for mode in modes[::1 if trial % 2 == 0 else -1]:
                if trial > 2 and mode not in "01":
                    continue
                path = OUT / f"{model.stem}-diag{mode}-{trial}.gcode"
                proc = subprocess.run(command("probe", model, path), env=dict(os.environ, FILTER_TRACE=mode),
                                      capture_output=True, text=True, timeout=90)
                log = proc.stdout + proc.stderr
                if proc.returncode or "[error]" in log:
                    raise RuntimeError((path, log[-1500:]))
                traces = re.findall(r"FILTER2265 [0-9 -]+", log)
                if mode in "TD":
                    path.with_suffix(".trace").write_text("\n".join(traces))
                digest, layers, count = inspect_gcode(path)
                material = re.search(r";Filament used: ([0-9.]+)m", path.read_text()).group(1)
                w.writerow([model.stem, mode, trial, digest, layers, count, len(traces), material])
                results[mode][(digest[:8], count, len(traces))] += 1
        print(model.stem, {m: dict(c) for m, c in results.items()})
        f.flush()
