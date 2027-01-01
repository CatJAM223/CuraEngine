"""Compare machine instructions for the same models on two CuraEngine builds."""
import csv, hashlib, os, re, statistics, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

def inspect_gcode(path):
    lines = path.read_text(errors="replace").splitlines()
    steps = [l.partition(";")[0].strip() for l in lines]
    steps = [l for l in steps if l]
    layers = [l for l in lines if l.startswith(";LAYER:")]
    if not layers or not any(re.match(r"G1 .*\b[XY]", x) and " E" in x for x in steps):
        raise ValueError(f"Missing layers or extrusion in {path}")
    if any(re.search(r"(?i)(?:^|\s)[XYZEF][-+]?(?:nan|inf)", l) for l in steps):
        raise ValueError(f"Non-finite coordinate in {path}")
    digest = hashlib.sha256("\n".join(steps).encode()).hexdigest()
    return digest, len(layers), len(steps)

def command(b, model, path):
    defs = ROOT / "definitions"
    return [str(ROOT / b), "slice", "-m1", "--force-read-parent", "--force-read-nondefault", "-j", str(defs / "fdmprinter.def.json"),
           "-s", "layer_height=0.2", "-s", "layer_height_0=0.2",
           "-s", "adhesion_type=none", "-s", "center_object=true",
           "-e0", "-j", str(defs / "fdmextruder.def.json"),
           "-s", "machine_nozzle_size=0.4", "-l", str(model), "-o", str(path)]

def run():
    models = sorted((ROOT / "models").glob("*.stl"))
    assert len(models) == 30
    defs = ROOT / "definitions"
    os.environ["CURA_ENGINE_SEARCH_PATH"] = str(defs)
    os.environ["OMP_NUM_THREADS"] = "1"
    builds = ["base", "patched"]
    failures = []
    with (OUT / "comparison.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["model", "build", "digest", "layers", "commands", "median_seconds", "same_as_base"])
        for index, model in enumerate(models):
            runs = {b: [] for b in builds}
            for trial in range(3):
                for b in builds[::1 if (trial + index) % 2 == 0 else -1]:
                    path = OUT / f"{model.stem}-{b}-{trial}.gcode"
                    cmd = command(b, model, path)
                    try:
                        with path.with_suffix(".log").open("w") as log:
                            start = time.perf_counter()
                            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=90)
                            elapsed = time.perf_counter() - start
                        if "[error]" in path.with_suffix(".log").read_text(errors="replace"):
                            raise ValueError(f"Engine error in {path}")
                        runs[b].append((inspect_gcode(path), elapsed))
                    except (ValueError, OSError, subprocess.SubprocessError) as exc:
                        failures.append((model.name, b, trial, str(exc)))
            for b in builds:
                if len(runs[b]) != 3:
                    continue
                result = runs[b][0][0]
                if any(r[0] != result for r in runs[b]):
                    failures.append((model.name, b, "inconsistent repeated slices"))
                same = bool(runs["base"]) and result == runs["base"][0][0]
                writer.writerow([model.name, b, *result, statistics.median(t for _,t in runs[b]), same])
                if not same:
                    print("Review changed instructions:", model.name, b)
                    def instructions(version):
                        source = OUT / f"{model.stem}-{version}-0.gcode"
                        if not source.exists():
                            return []
                        return [s for line in source.read_text(errors="replace").splitlines()
                                if (s := line.partition(";")[0].strip())]
                    left, right = instructions("base"), instructions("patched")
                    print("Commands", len(left), len(right), "layers", result[1])
                    print("First difference", next(((i, x, y) for i, (x, y) in enumerate(zip(left, right))
                                                    if x != y), "length only"))
            f.flush()
    with (OUT / "comparison.csv").open() as report:
        rows = list(csv.DictReader(report))
    for b in builds:
        group = [row for row in rows if row["build"] == b]
        print(b, len(group), "models, sum of medians", sum(float(r["median_seconds"]) for r in group))
        print(b, "different from base:", [r["model"] for r in group if r["same_as_base"] != "True"])
    if failures:
        raise SystemExit(str(failures[:10]))

if __name__ == "__main__":
    run()
