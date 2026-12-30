"""Inside the bngsim image (the one that runs bngsim, not the test images): every
model format it promises loads and simulates, checked against the exact
solution of A -> 0 (tests/bngsim_image/smoke.py). Run against a built image:

    BNGSIM_RUN_IMAGE=bngsim-run:latest python -m pytest tests/test_bngsim_image.py

Skipped when BNGSIM_RUN_IMAGE is not set (CI sets it after building).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
IMAGE = os.environ.get("BNGSIM_RUN_IMAGE", "")
ARCH = os.environ.get("BNGSIM_DOCKER_ARCH", "arm64" if "arm64" in IMAGE else "amd64")
pytestmark = pytest.mark.skipif(not IMAGE, reason="set BNGSIM_RUN_IMAGE to a built bngsim image")


def run(*cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}",
                           "-v", f"{ROOT / 'tests' / 'bngsim_image'}:/check:ro", IMAGE, *cmd],
                          capture_output=True, text=True, timeout=600)


def test_every_format_loads_and_matches_the_exact_solution():
    r = run("python", "/check/smoke.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "all checks passed" in r.stdout
    assert "Antimony: matches" in r.stdout  # both architectures: arm64's is built in the image


def test_bngpath_names_bionetgen_and_perl_runs_it():
    r = run("bash", "-c", 'perl "$BNGPATH/BNG2.pl" -v')
    assert r.returncode == 0 and "BioNetGen version 2.9.3" in r.stdout, r.stdout + r.stderr


def test_python_is_what_the_image_runs():
    r = run("python", "-c", "import bngsim, sys; print(bngsim.__version__); sys.exit(0)")
    assert r.returncode == 0 and r.stdout.strip(), r.stderr


def test_bngsim_s_core_finds_every_library_it_links():
    """The arm64 core is built here and links the system's KLU and LAPACK: each
    must be installed in the image, not only in the stage that built it."""
    r = run("bash", "-c", 'ldd "$(python -c "import bngsim._bngsim_core as c; print(c.__file__)")"')
    assert r.returncode == 0, r.stderr
    assert "not found" not in r.stdout, r.stdout


def test_a_user_other_than_root_compiles_a_model():
    """docker run --user: bngsim's caches live under $HOME, which must be
    writable by any user, or codegen fails with "Permission denied: '/.cache'"."""
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", IMAGE,
                        "python", "-c",
                        "import bngsim; s = bngsim.Simulator(bngsim.Model.load('/examples/receptor.bngl'),"
                        " method='ode', codegen=True); s.run(t_span=(0, 1), n_points=2); print(s.codegen_backend)"],
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.strip().splitlines()[-1] in ("cc", "mir"), r.stdout


def test_the_examples_run_and_agree_with_their_exact_answers():
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", IMAGE,
                        "python", "/examples/run.py"], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    exact, simulated = re.search(r"equilibrium, exact: ([\d.]+)\s+simulated: ([\d.]+)", r.stdout).groups()
    assert exact == simulated == "425.8", r.stdout
    for t, a, want in re.findall(r"t = (\d)\s+A =\s+([\d.]+)\s+exact\s+([\d.]+)", r.stdout):
        assert a == want, (t, a, want)


# ── the jupyter image (BNGSIM_JUPYTER_IMAGE) ────────────────────────────────

JUPYTER = os.environ.get("BNGSIM_JUPYTER_IMAGE", "")
needs_jupyter = pytest.mark.skipif(not JUPYTER, reason="set BNGSIM_JUPYTER_IMAGE to a built jupyter image")


@needs_jupyter
def test_the_tour_notebook_runs_and_agrees_with_its_exact_answers():
    """Every cell runs, as a user other than root; both plots are drawn; the numbers are exact. (A kernel
    can take over a minute to start where the image is emulated, hence the startup timeout.)"""
    script = ("jupyter nbconvert --to notebook --execute --ExecutePreprocessor.startup_timeout=300 "
              "/examples/tour.ipynb --output /tmp/t.ipynb >/dev/null && "
              "python -c \"import json; nb = json.load(open('/tmp/t.ipynb')); "
              "outs = [o for c in nb['cells'] if c['cell_type'] == 'code' for o in c['outputs']]; "
              "print('errors', sum(o['output_type'] == 'error' for o in outs)); "
              "print('plots', sum('image/png' in o.get('data', {}) for o in outs)); "
              "print(''.join(t for o in outs for t in o.get('text', [])))\"")
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", JUPYTER,
                        "bash", "-c", script], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "errors 0" in r.stdout and "plots 2" in r.stdout, r.stdout
    assert "exact 425.83, simulated 425.83" in r.stdout, r.stdout
    for a, want in re.findall(r"A =\s+([\d.]+)\s+exact\s+([\d.]+)", r.stdout):
        assert a == want


@needs_jupyter
def test_jupyterlab_asks_for_its_token_and_opens_in_work(tmp_path):
    import time
    import urllib.error
    import urllib.request

    (tmp_path / "mine.txt").write_text("x")
    # As the README says to run it: as the user who owns the mounted folder. On
    # Linux any other user cannot see into a private folder (Docker Desktop on a
    # Mac does not check), and Jupyter reports it as not found.
    me = f"{os.getuid()}:{os.getgid()}"
    cid = subprocess.run(["docker", "run", "-d", "--rm", "--platform", f"linux/{ARCH}", "--user", me,
                          "-p", "127.0.0.1::8888", "-v", f"{tmp_path}:/work", JUPYTER],
                         capture_output=True, text=True, check=True).stdout.strip()
    try:
        port = subprocess.run(["docker", "port", cid, "8888"], capture_output=True, text=True,
                              check=True).stdout.split(":")[-1].strip()
        token = ""
        for _ in range(60):
            m = re.search(r"token=([0-9a-f]+)", subprocess.run(["docker", "logs", cid], capture_output=True,
                                                               text=True).stderr)
            if m:
                token = m.group(1)
                break
            time.sleep(1)
        assert token, "JupyterLab printed no token"
        base = f"http://127.0.0.1:{port}"
        with pytest.raises(urllib.error.HTTPError) as no_token:
            urllib.request.urlopen(f"{base}/api/contents/", timeout=10)
        assert no_token.value.code == 403
        work = json.load(urllib.request.urlopen(f"{base}/api/contents/work?token={token}", timeout=10))
        assert [c["name"] for c in work["content"]] == ["mine.txt"]
        tour = json.load(urllib.request.urlopen(f"{base}/api/contents/examples/tour.ipynb?token={token}&content=0",
                                                timeout=10))
        assert tour["type"] == "notebook" and tour["writable"]
        lab = urllib.request.urlopen(f"{base}/lab?token={token}", timeout=10).read().decode()
        assert re.search(r'"preferredPath":\s*"work"', lab)
    finally:
        subprocess.run(["docker", "stop", cid], capture_output=True)


def test_the_image_runs_as_its_own_user_not_root():
    """With no --user, the image is bngsim (uid 1000); /work and $HOME are writable."""
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", IMAGE, "bash", "-c",
                        "id -un; id -u; touch /work/x $HOME/.cache/x && echo writable"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.split() == ["bngsim", "1000", "writable"], r.stdout


@needs_jupyter
def test_jupyter_runs_as_its_own_user_too():
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", JUPYTER, "bash", "-c",
                        "id -u; jupyter lab --version >/dev/null && echo lab"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and r.stdout.split() == ["1000", "lab"], r.stdout + r.stderr


LESSONS = ["1-equilibrium.ipynb", "2-ode-and-stochastic.ipynb", "3-binding-and-dose-response.ipynb",
           "4-enzyme-kinetics.ipynb"]


@needs_jupyter
@pytest.mark.parametrize("lesson", LESSONS)
def test_each_lesson_runs_and_agrees_with_its_answers(lesson):
    """Every cell runs, as a user other than root and the image's own; its plots are drawn; each
    "exact X, simulated Y" printed agrees to the digits shown (the Michaelis-Menten law, an
    approximation, to 0.1%)."""
    script = (f"cd /examples/lessons && jupyter nbconvert --to notebook --execute "
              f"--ExecutePreprocessor.startup_timeout=300 {lesson} --output /tmp/l.ipynb >/dev/null && "
              "python -c \"import json; nb = json.load(open('/tmp/l.ipynb')); "
              "outs = [o for c in nb['cells'] if c['cell_type'] == 'code' for o in c['outputs']]; "
              "print('errors', sum(o['output_type'] == 'error' for o in outs)); "
              "print('plots', sum('image/png' in o.get('data', {}) for o in outs)); "
              "print(''.join(t for o in outs for t in o.get('text', [])))\"")
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", JUPYTER,
                        "bash", "-c", script], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "errors 0" in r.stdout and "plots 2" in r.stdout, r.stdout
    pairs = re.findall(r"exact ([\d.]+), simulated ([\d.]+)", r.stdout)
    laws = re.findall(r"Michaelis-Menten ([\d.]+), simulated ([\d.]+)", r.stdout)
    assert pairs or laws, r.stdout
    for want, got in pairs:
        assert want == got, (want, got)
    for want, got in laws:
        assert abs(float(got) - float(want)) <= 1e-3 * float(want), (want, got)


def test_the_curated_models_run_and_agree_with_bionetgen_s_reference():
    """/examples/models/run.py: each of the twelve files' own actions through bngsim.run_bngl, as a
    user other than the image's, from a folder that user cannot write to; the ten with an ODE run
    end where BNG2.pl's reference output does."""
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", IMAGE,
                        "python", "/examples/models/run.py"], capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(re.findall(r"^\S+\.bngl: ", r.stdout, re.M)) == 12, r.stdout
    assert len(re.findall(r"largest relative difference \S+  agree$", r.stdout, re.M)) == 10, r.stdout
    assert "DIFFER" not in r.stdout and "every ODE run compared agrees with its reference" in r.stdout, r.stdout
    assert "scan: scan of alpha_2, 100 points, ode" in r.stdout and "ssa: ssa, t = 0 to 400" in r.stdout, r.stdout


def test_the_curated_models_script_refuses_a_name_it_does_not_have():
    r = run("python", "/examples/models/run.py", "no_such_model")
    assert r.returncode == 1 and "not in models.json: no_such_model" in r.stderr, r.stdout + r.stderr


@needs_jupyter
def test_the_models_notebook_runs_and_agrees_with_the_reference():
    """Every cell runs, as a user other than root and the image's own; its six plots are drawn; the
    ten ODE models agree with their reference values."""
    script = ("cd /examples/models && jupyter nbconvert --to notebook --execute "
              "--ExecutePreprocessor.startup_timeout=300 --ExecutePreprocessor.timeout=1200 models.ipynb "
              "--output /tmp/m.ipynb >/dev/null && "
              "python -c \"import json; nb = json.load(open('/tmp/m.ipynb')); "
              "outs = [o for c in nb['cells'] if c['cell_type'] == 'code' for o in c['outputs']]; "
              "print('errors', sum(o['output_type'] == 'error' for o in outs)); "
              "print('plots', sum('image/png' in o.get('data', {}) for o in outs)); "
              "print(''.join(t for o in outs for t in o.get('text', [])))\"")
    r = subprocess.run(["docker", "run", "--rm", "--platform", f"linux/{ARCH}", "--user", "1234:1234", JUPYTER,
                        "bash", "-c", script], capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "errors 0" in r.stdout and "plots 6" in r.stdout, r.stdout
    assert len(re.findall(r"largest relative difference", r.stdout)) == 10 and "all agree" in r.stdout, r.stdout
    assert "species by species: 18 species" in r.stdout and "rules: 356 species" in r.stdout, r.stdout


def test_bng2_is_bionetgen_with_its_path_set():
    r = run("bng2", "-v")
    assert r.returncode == 0 and "BioNetGen version 2.9.3" in r.stdout, r.stdout + r.stderr


def test_the_agent_guide_is_in_the_image_for_its_own_release():
    """/examples/SKILL.md is what the image's own bngsim prints as its guide."""
    r = run("bash", "-c", "python -m bngsim skill | cmp - /examples/SKILL.md && head -2 /examples/SKILL.md")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.splitlines()[1] == "name: bngsim", r.stdout


def test_the_examples_carry_no_build_leftovers():
    r = run("bash", "-c", "find /examples -name '.*_cache' -o -name __pycache__ | head -5")
    assert r.returncode == 0 and r.stdout.strip() == "", r.stdout


def test_bngsim_vs_bng2_compares_each_ode_run_or_says_why_it_cannot():
    """amd64: both runs of two_runs.bngl agree with BNG2.pl's .gdat files, and a
    tolerance no two integrators meet makes them differ (exit 1). arm64: BNG2.pl's
    simulate has no run_network there, and the command says to use amd64 (exit 2)."""
    r = run("bngsim-vs-bng2", "/check/two_runs.bngl")
    if ARCH == "arm64":
        assert r.returncode == 2 and "linux/amd64" in r.stderr, r.stdout + r.stderr
        return
    assert r.returncode == 0, r.stdout + r.stderr
    assert "two_runs_first.gdat" in r.stdout and "two_runs.gdat" in r.stdout
    assert "all compared values agree" in r.stdout
    tight = run("bngsim-vs-bng2", "/check/two_runs.bngl", "--rtol", "1e-14", "--json")
    assert tight.returncode == 1, tight.stdout + tight.stderr
    assert json.loads(tight.stdout)["agree"] is False
