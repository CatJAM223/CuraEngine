"""Compare four release builds. Record control variability and require repeatable ordered builds."""
from collections import defaultdict
import csv
import os
import subprocess
import time

from compare import ROOT, OUT, command, inspect_gcode

os.environ["CURA_ENGINE_SEARCH_PATH"] = str(ROOT / "definitions")
variants = ["base", "filter", "ordered", "both"]
focus = {"web", "grid", "washer", "countersink"}
models = sorted((ROOT / "models").glob("*.stl"))
assert len(models) == 30
errors = []
with (OUT / "matrix.csv").open("w", newline="") as output:
    writer = csv.writer(output)
    writer.writerow(["model", "threads", "build", "trial", "digest", "layers", "commands", "seconds"])
    for model in models:
        for threads in [1, 4]:
            hashes = defaultdict(set)
            layer_counts = set()
            trials = 10 if model.stem in focus else 3
            for i in range(trials):
                for j in range(len(variants)):
                    build = variants[(i + j) % len(variants)]
                    path = OUT / f"{model.stem}-{build}{threads}-{i}.gcode"
                    cmd = command(build, model, path)
                    cmd[cmd.index("-m1")] = f"-m{threads}"
                    start = time.perf_counter()
                    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=100)
                    elapsed = time.perf_counter() - start
                    if proc.returncode or "[error]" in proc.stdout + proc.stderr:
                        path.with_suffix(".log").write_text(proc.stdout + proc.stderr)
                        errors.append(str(path))
                        continue
                    digest, layers, count = inspect_gcode(path)
                    writer.writerow([model.stem, threads, build, i, digest, layers, count, elapsed])
                    if digest in hashes[build]:
                        path.unlink()
                    hashes[build].add(digest)
                    layer_counts.add(layers)
            output.flush()
            print("MATRIX", model.stem, threads, {k:len(v) for k,v in hashes.items()},
                  "order changes output", hashes["base"] != hashes["ordered"],
                  "filter changes ordered output", hashes["ordered"] != hashes["both"])
            if len(layer_counts) != 1:
                errors.append((model.stem, threads, "layer count"))
            for build in ["ordered", "both"]:
                if len(hashes[build]) != 1:
                    errors.append((model.stem, threads, build, "repeatability"))
if errors:
    raise SystemExit(str(errors[:20]))
