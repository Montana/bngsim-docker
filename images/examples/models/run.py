"""Run the curated models: each file's own actions, as BNG2.pl would run them,
and each ODE run's end against BioNetGen's reference values (models.json).

    docker run --rm montanamendy/bngsim python /examples/models/run.py
    docker run --rm montanamendy/bngsim python /examples/models/run.py genetic_switch_gardner2000

The models are from BNGL-Models (https://github.com/wshlavacek/BNGL-Models),
CC BY 4.0, unchanged: see README.md and LICENSE beside this file.
"""

import json
import sys
import time
from pathlib import Path

import bngsim

HERE = Path(__file__).resolve().parent
RTOL = 1e-4
catalog = json.loads((HERE / "models.json").read_text(encoding="utf-8"))
names = [a.removesuffix(".bngl") for a in sys.argv[1:]]
unknown = sorted(set(names) - {m["file"].removesuffix(".bngl") for m in catalog})
if unknown:
    sys.exit(f"not in models.json: {', '.join(unknown)}")

print(f"bngsim {bngsim.__version__}\n")
differ = 0
for entry in catalog:
    if names and entry["file"].removesuffix(".bngl") not in names:
        continue
    started = time.monotonic()
    out = bngsim.run_bngl(HERE / entry["file"])
    print(f"{entry['file']}: {entry['title']}  ({time.monotonic() - started:.1f} s)")
    for run in out.runs:
        e = run.experiment
        if run.kind == "scan":
            print(f"  {run.label}: scan of {e.scan_parameter}, {len(run.scan_values)} points, {run.method}")
        else:
            print(f"  {run.label}: {run.method}, t = {e.t_span[0]:g} to {e.t_span[1]:g}, {e.n_points} points")
    check = entry.get("check")
    if check:
        # The last ODE run labelled "ode" ends where the reference file does.
        result = [r for r in out.runs if r.kind == "simulate" and r.label == "ode"][-1].result
        assert abs(result.time[-1] - check["time"]) < 1e-9, (result.time[-1], check["time"])
        worst = max(abs(result.observables[n][-1] - v) / abs(v) for n, v in check["values"].items())
        agree = worst <= RTOL
        differ += not agree
        print(f"  against BioNetGen's reference at t = {check['time']:g}: {len(check['values'])} observables, "
              f"largest relative difference {worst:.1e}  {'agree' if agree else 'DIFFER'}")
    print()

if differ:
    sys.exit(f"{differ} model(s) differ from the reference beyond rtol {RTOL:g}")
print(f"every ODE run compared agrees with its reference (rtol {RTOL:g})")
