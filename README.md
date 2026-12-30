<img width="920" height="250" alt="bngsim-docker-card svg" src="https://github.com/user-attachments/assets/7c1895fc-6c6d-4b5c-ab48-a2996ecfe862" />

# bngsim-docker

Docker images and a small CLI for running [bngsim](https://github.com/lanl/bngsim)'s tests on Linux, and an image for running bngsim itself.

**Just want to run bngsim?** [`montanamendy/bngsim`](https://hub.docker.com/r/montanamendy/bngsim) has it installed with BioNetGen, so a BNGL model loads with no Perl or BioNetGen to set up. See [Run bngsim](#run-bngsim). **Teaching with it?** See [For teachers](#for-teachers): students can open it in the browser with nothing installed.

[![Launch in the browser](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/tour.ipynb)

A fix that depends on rounding can pass on Apple Silicon and fail on CI's x86-64 Linux. These images let a bngsim tree be built from source and tested on Linux, on a Mac or anywhere Docker runs, before its pull request is opened. The Debian image is the one [bngsim-preflights](https://github.com/Montana/bngsim-preflights)' `linux_check.py` runs (`bngsim-linux-amd64:latest`), written down so it can be rebuilt the same way.

The images hold only the toolchain. Each run copies a bngsim tree in, without its `.venv`, `build`, `.git`, logs and compiled cores, and builds it there with `uv sync`. So the build is the container's own, and nothing is written back to the tree.

## Run bngsim

[bngsim](https://github.com/lanl/bngsim), the BioNetGen simulation engine from Los Alamos National Laboratory, installed and ready: the release from PyPI, with BioNetGen 2.9.3 (so `.bngl` models load through BNG2.pl, with Perl and `$BNGPATH` set up), pandas, xarray and h5py, and a C compiler for bngsim's compiled right-hand sides. It reads BNGL, SBML, Antimony and BioNetGen `.net` models, and runs ODE and stochastic simulations.

Try it first: the image carries examples, a rule-based ligand-receptor model (BNGL) and an SBML model, run and compared with their exact answers:

```bash
docker run --rm montanamendy/bngsim python /examples/run.py
docker run --rm -v "$PWD":/work montanamendy/bngsim cp -r /examples /work/   # copy them, to start your own
```

Then your own models:

```bash
docker run --rm -v "$PWD":/work montanamendy/bngsim python simulate.py
docker run --rm -it -v "$PWD":/work montanamendy/bngsim        # a Python prompt, your files in /work
```

with, for example, `simulate.py`:

```python
import bngsim

model = bngsim.Model.load("model.bngl")          # or .xml (SBML), .ant (Antimony), .net
result = bngsim.Simulator(model, method="ode").run(t_span=(0, 10), n_points=101)
print(result.observables["Atot"])
```

The image runs as an ordinary user, `bngsim` (uid 1000), not as root. On Linux, add `--user "$(id -u):$(id -g)"` so the files a run writes into your folder are yours, and so it can write to a folder uid 1000 cannot; Docker Desktop (macOS, Windows) needs nothing. Any user works: bngsim's compiled models and generated networks are cached in a home folder every user can write to, and `--user root` is still there when you need it.

| Tag | |
|---|---|
| `latest`, `jupyter` | the newest bngsim release; the second with JupyterLab and matplotlib |
| `0.19`, `0.19-jupyter` | the newest release in the 0.19 series (patch releases arrive; 0.20 does not) |
| `0.19.0`, `0.19.0-jupyter` | one release, for good: pin this for a course or a paper |
| `0.19.0-amd64`, `0.19.0-jupyter-arm64`, ... | one architecture |

A new bngsim release on PyPI is published within a day (the publish job checks daily), and every image is rebuilt weekly. The base images are pinned by digest, so a rebuild starts from the same Debian or Ubuntu each time; the base's own security fixes arrive when its digest is moved on in the Dockerfile.

**What is inside, and how it was built.** Every image carries an SBOM (the list of every package in it, Debian's and Python's) and its build provenance (the commit and workflow that built it), attached when it is published; Docker Hub shows them, and so does

```bash
docker buildx imagetools inspect montanamendy/bngsim:latest --format '{{json .SBOM}}'
docker buildx imagetools inspect montanamendy/bngsim:latest --format '{{json .Provenance}}'
```

Each image is also scanned for known vulnerabilities ([Trivy](https://trivy.dev), high and critical with a fix available, [`scripts/scan-image.sh`](scripts/scan-image.sh)) before it is pushed; the report is in the summary of each [publish run](https://github.com/Montana/bngsim-docker/actions/workflows/publish.yml). It is a report, not a gate: the weekly rebuild is what takes the fixes in.

### Against BioNetGen

`bng2` is BNG2.pl 2.9.3 with `BNGPATH` set, and `bngsim-vs-bng2` runs a `.bngl` file's actions through both, BNG2.pl and `bngsim.run_bngl`, and compares every ODE run on every observable at every output time BNG2.pl wrote (exit 1 where a value differs beyond `--rtol`, default 1e-6; `--json` for one JSON object):

```bash
docker run --rm --platform linux/amd64 -v "$PWD":/work montanamendy/bngsim bngsim-vs-bng2 model.bngl
```

```
model.bngl: BNG2.pl against bngsim 0.19.0, rtol 1e-06
  run 1 (first), model_first.gdat:
    Atot             BNG2.pl 50.915783      bngsim 50.915783      max rel diff 3.21e-08  agree
    Btot             BNG2.pl 49.084217      bngsim 49.084217      max rel diff 4.21e-08  agree
all compared values agree
```

One line that anyone can run, for an issue or a pull request that says bngsim and BioNetGen disagree. BNG2.pl generates networks on either architecture, but its `simulate` runs BioNetGen's `run_network`, which is x86-64 only: use `--platform linux/amd64` (emulated on Apple Silicon); on arm64 the command says so. Stochastic and network-free runs, and scans, are listed and not compared.

**The agent guide.** `/examples/SKILL.md` is bngsim's guide for the image's own release, as a `SKILL.md` for a coding agent. Write it to wherever your agent reads its skills:

```bash
docker run --rm montanamendy/bngsim:0.19.0 cat /examples/SKILL.md > SKILL.md
```

### In a notebook

```bash
docker run --rm -p 8888:8888 -v "$PWD":/work montanamendy/bngsim:jupyter
```

then open the `http://127.0.0.1:8888/lab?token=...` address it prints. JupyterLab opens in your folder (`/work`); `examples/tour.ipynb`, one level up, simulates the ligand-receptor model, plots ODE against stochastic runs, and checks the results against exact answers. On Linux, add `--user "$(id -u):$(id -g)"`, as above. The token stays on: anyone who can reach the port could otherwise run code.

On arm64 (Apple Silicon, Graviton), PyPI has no bngsim or antimony wheel for Linux: the image builds both from source ([`scripts/build-antimony.sh`](scripts/build-antimony.sh) for antimony, as antimony's own CI builds it), so the image is the same on either architecture, Antimony models included.

Each image is checked before it is published: a BNGL model through BNG2.pl, an SBML model and an Antimony model are simulated and compared with the exact solution, and an SSA run with its seed; the image's own user, and another, compile a model; the examples, the tour and the four lessons agree with their answers, and the twelve published models run and agree with BioNetGen's reference results ([`tests/test_bngsim_image.py`](tests/test_bngsim_image.py)). Build it locally with `python bngsim_docker.py build --kind bngsim` (`--bngsim-version` for another release).

## For teachers

**In the browser, nothing installed.** This link opens JupyterLab with bngsim, BioNetGen and the examples, on [mybinder.org](https://mybinder.org), a free public service:

[![Launch in the browser](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/tour.ipynb)

It opens on `examples/tour.ipynb`: a rule-based ligand-receptor model in BNGL, simulated as ODEs and stochastically, plotted, and checked against its exact answer; and an SBML model. Students can edit and run every cell. The link serves the `binder` branch, which the publish job moves only when the Jupyter image changes, so a launch is quick and runs the image that passed its checks. A Binder session is temporary (it ends after a while idle, and nothing is kept), and the first launch after an update can take a few minutes while Binder builds it. For coursework that must be kept, use Docker.

**Four lessons**, each about one class period, in `examples/lessons`. Each has a short BNGL model beside it, plots, a check against the exact answer (or a classic law), and a "Try it" section of questions to change and rerun:

| Lesson | Students | Open it in the browser |
|---|---|---|
| 1. Mass action and equilibrium | watch `A + B <-> C` settle, see the forward and reverse rates meet, solve for the equilibrium and check `K = kf/kr` | [launch](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/lessons/1-equilibrium.ipynb) |
| 2. Deterministic and stochastic | run a 20-molecule decay as an ODE and as single random histories, and find the ODE as the mean of 500 | [launch](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/lessons/2-ode-and-stochastic.ipynb) |
| 3. Binding and dose response | scan a ligand over five orders of magnitude, read `Kd` off the curve, and see when `L/(L + Kd)` stops holding | [launch](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/lessons/3-binding-and-dose-response.ipynb) |
| 4. Enzyme kinetics | measure an enzyme's rate at nine substrate amounts and recover Michaelis–Menten, `Km` and `Vmax`, from the elementary reactions | [launch](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/lessons/4-enzyme-kinetics.ipynb) |

**Published models.** `examples/models` has twelve models from the literature, in BNGL: a genetic toggle switch, the lac operon, kinetic proofreading, EGFR signaling (species by species, and as rules that imply 356 species), MAPK oscillations, apoptosis, isotopomer labeling, a COVID-19 epidemic, a circadian clock, predator and prey, and bursty gene expression. They are from [BNGL-Models](https://github.com/wshlavacek/BNGL-Models), the collection curated by Bill Hlavacek (CC BY 4.0), unchanged; each file cites its paper and ends with the simulations it was written for, which `bngsim.run_bngl` runs as written. `models.ipynb` plots five of them and checks every ODE run against BioNetGen's reference results ([launch](https://mybinder.org/v2/gh/Montana/bngsim-docker/binder?urlpath=lab/tree/examples/models/models.ipynb)); [`images/examples/models`](images/examples/models) lists them, with what was left out and why. Without Jupyter:

```bash
docker run --rm montanamendy/bngsim python /examples/models/run.py
```

**With Docker, the same for every student:**

```bash
docker run --rm -p 8888:8888 -v "$PWD":/work montanamendy/bngsim:jupyter
```

then open the `http://127.0.0.1:8888/lab?token=...` address it prints; work saved in `/work` is in the folder the command was run from. To give a whole class the identical version for a course, name it: `montanamendy/bngsim:0.19.0-jupyter`. The same images are on `montanamendy/bngsim-linux` too, as `jupyter` and `run`.

**Without Jupyter**, one command runs the examples and prints the results with their exact answers:

```bash
docker run --rm montanamendy/bngsim python /examples/run.py
```

## How a run goes

This is how a run goes when using `bngsim-docker`: 

<img width="2268" height="1360" alt="mermaid-diagram" src="https://github.com/user-attachments/assets/dda8248b-a5c7-4ffc-bc32-3c0f8fea1466" />


## Contents

- [Run bngsim](#run-bngsim)
- [For teachers](#for-teachers)
- [How a run goes](#how-a-run-goes)
- [The images](#the-images)
- [Which image for which question](#which-image-for-which-question)
- [Quick start](#quick-start)
- [Pull from Docker Hub](#pull-from-docker-hub)
- [Commands](#commands)
- [Settings](#settings)
- [Compose](#compose)
- [The compiler cache](#the-compiler-cache)
- [Failures that are the container's](#failures-that-are-the-containers)
- [Troubleshooting](#troubleshooting)
- [What is in the repository](#what-is-in-the-repository)
- [Tests and CI](#tests-and-ci)
- [Requirements](#requirements)

## The images

| | `bngsim-linux-amd64` / `-arm64` | `bngsim-linux-ubuntu` | `bngsim-linux-bionetgen` |
|---|---|---|---|
| **What it is for** | the everyday Linux check | reproducing bngsim's CI | the tests that need BNG2.pl |
| **Dockerfile** | [`images/Dockerfile`](images/Dockerfile) | [`images/Dockerfile.ubuntu`](images/Dockerfile.ubuntu) | [`images/Dockerfile.bionetgen`](images/Dockerfile.bionetgen) |
| **`--kind`** | `debian` (the default) | `ubuntu` | `bionetgen` |
| **OS** | Debian 12 (bookworm) | Ubuntu 26.04 (resolute), as `ubuntu-latest` | Debian 12 |
| **C library** | glibc 2.36 | glibc 2.43 | glibc 2.36 |
| **Compiler** | gcc 12.2 | gcc 15.2 | gcc 12.2 |
| **CMake / Ninja** | 3.25 / 1.11 | 4.2 / 1.13 | 3.25 / 1.11 |
| **Python** | 3.12.16 (the `python` image) | 3.12.14 (from uv, as CI) | 3.12.16 |
| **uv** | 0.12.18 | 0.12.18 | 0.12.18 |
| **KLU** | SuiteSparse 5.12 from apt | built from source, as CI and an sdist install do | SuiteSparse 5.12 from apt |
| **Extra `uv sync` installs** | `test` | `dev` (Antimony, RoadRunner, JAX, ...), as CI | `test` |
| **ccache** | yes | yes | yes |
| **BioNetGen** | no | no | 2.9.3, sha256-checked, absolute `BNGPATH` |
| **Platforms** | `linux/amd64`, `linux/arm64` | `linux/amd64` | `linux/amd64` (BioNetGen ships x86-64 only) |
| **Pinned by** | exact Python and Debian tags, and the image's digest | the Ubuntu image's digest | the base, plus BioNetGen's sha256 |

The versions are read from the built images; `tests/test_container.py` checks the ones that matter inside each.

## Which image for which question

| The question | Run |
|---|---|
| Does my change pass on x86-64 Linux at all? | `test --tree .` |
| A CI leg failed and I can't reproduce it on the Mac | `test --tree . --kind ubuntu` |
| Is a ulp-sensitive solver change the same on Linux? | `test --tree . --kind ubuntu` (CI's libm), then `--kind debian` for a second glibc |
| Is this failure mine or main's? | `compare --tree . --main ~/work/bngsim-main` |
| Do the BNG2.pl / NFsim parity tests pass? | `test --tree . --kind bionetgen` |
| Does it pass on 64-bit Arm Linux? | `test --tree . --arch arm64` (native speed on Apple Silicon; antimony, which has no Linux aarch64 wheel, is built from source in the image, so the whole suite runs) |
| I want to poke at the build by hand | `shell --tree .` |

## Quick start

```bash
git clone https://github.com/Montana/bngsim-docker && cd bngsim-docker

python bngsim_docker.py build                        # bngsim-linux-amd64:latest
python bngsim_docker.py build --kind ubuntu          # bngsim-linux-ubuntu:latest
python bngsim_docker.py build --kind bionetgen       # the amd64 image, then BioNetGen on it
python bngsim_docker.py probe                        # does a container start?

python bngsim_docker.py test --tree ~/work/bngsim    # the whole of python/tests
python bngsim_docker.py test --tree ~/work/bngsim --tests python/tests/test_x.py
python bngsim_docker.py test --tree ~/work/bngsim --tests 'python/tests/test_sbml*.py'   # quoted: expanded in the tree
python bngsim_docker.py test --tree ~/work/bngsim --tests-from touched.txt   # one target a line
prepr_check.py --list-touched-tests | python bngsim_docker.py test --tree . --tests-from -   # bngsim-preflights' list
python bngsim_docker.py test --tree ~/work/bngsim --kind ubuntu
python bngsim_docker.py compare --tree ~/work/branch --main ~/work/main
python bngsim_docker.py compare --tree ~/work/branch --merge-main   # main: the one it was merged with
python bngsim_docker.py test --tree ~/work/bngsim --merge-main   # its commit merged with main
python bngsim_docker.py test --tree ~/work/bngsim --merge-main --uncommitted   # and its edits not yet committed
python bngsim_docker.py test --tree ~/work/bngsim --pr 1774      # a pull request's head
python bngsim_docker.py test --pr 1774                           # from anywhere: clones lanl/bngsim for it
python bngsim_docker.py shell --tree ~/work/bngsim   # a shell, the tree copied to /src

python bngsim_docker.py bng2 model.bngl              # BNG2.pl 2.9.3; files to bng2-out/model

python bngsim_docker.py clean --dry-run              # what clean would remove, with sizes
python bngsim_docker.py clean                        # remove the compiler caches
python bngsim_docker.py clean --images               # and the images
```

## Pull from Docker Hub

The images are published at [`montanamendy/bngsim-linux`](https://hub.docker.com/r/montanamendy/bngsim-linux), built from this repository's Dockerfiles, so a run need not build them first:

| Tag | Image | Architectures |
|---|---|---|
| `debian`, `latest`, `test` | the Debian image (`test` names it for `bngsim-test`) | amd64, arm64 |
| `ubuntu` | the Ubuntu image, set up as bngsim's CI | amd64 |
| `bionetgen` | the Debian image with BioNetGen 2.9.3 | amd64 |

Each is also tagged per architecture (`debian-amd64`, `debian-arm64`, `ubuntu-amd64`, `bionetgen-amd64`), and with the day and commit it was built from (`debian-20261127-18dcf7e`): a fixed tag, to rerun a result on the very image it came from after `latest` has moved on.

CI publishes them ([`publish.yml`](.github/workflows/publish.yml)): when the Dockerfiles change on main, weekly with every layer built anew (`build --fresh`) on the base each Dockerfile pins by digest, and on demand. Each image is built on a native runner of its architecture, with an SBOM and its provenance, checked inside and scanned before it is pushed, and every tag is checked to name this repository as its source and to carry both attestations.

### In one command, with nothing else installed

Each test image carries `bngsim-test`: it fetches bngsim from GitHub (a pull request, a branch or tag, or main), builds it, and runs its tests. No clone of this repository, no checkout of bngsim:

```bash
docker run --rm montanamendy/bngsim-linux:test bngsim-test --pr 1774                  # a pull request's head
docker run --rm montanamendy/bngsim-linux:test bngsim-test --pr 1774 --merge-main     # merged with main, as CI tests it
docker run --rm montanamendy/bngsim-linux:test bngsim-test --ref main python/tests/test_x.py
docker run --rm montanamendy/bngsim-linux:ubuntu bngsim-test --pr 1774           # in the image set up as CI
docker run --rm -v ~/work/bngsim:/tree:ro montanamendy/bngsim-linux:test bngsim-test  # your own checkout
```

The first build compiles bngsim (10 to 20 minutes on a laptop). A volume at `/ccache` keeps the compiles, so the next run takes about half a minute: add `-v bngsim-ccache:/ccache`. A merge that conflicts stops the run and names the files. The exit status is pytest's: 0 where every test passed, 1 where one failed, so the command can gate a script. `bngsim-test --help` lists the rest.

The CLI below does more: it sorts failures against main (`compare`) and against the standing ones, keeps a cache per image for you, and tests a tree merged with main.

### With the CLI

Give one to any command with `--image`; `--arch` picks the architecture of a multi-architecture tag:

```bash
python bngsim_docker.py test --tree ~/work/bngsim --image montanamendy/bngsim-linux:debian --arch arm64
python bngsim_docker.py test --tree ~/work/bngsim --image montanamendy/bngsim-linux:ubuntu
python bngsim_docker.py bng2 model.bngl --image montanamendy/bngsim-linux:bionetgen
```

Or tag it with the local name the CLI (and bngsim-preflights' `linux_check.py`) uses by default:

```bash
docker pull --platform linux/amd64 montanamendy/bngsim-linux:debian
docker tag montanamendy/bngsim-linux:debian bngsim-linux-amd64:latest
```

The staleness check works on these too: each image carries the Dockerfiles it was built from, and `test` warns when this repository's have changed since, the sign to build locally instead.

## Commands

| Command | What it does | Exit status |
|---|---|---|
| `build` | builds the `--kind` / `--arch` image (for `bionetgen`, the Debian image first) | docker build's |
| `probe` | starts a container and checks `uname -m`; not `docker info` | 0 if a container starts |
| `doctor` | `probe`; if nothing starts, restarts Docker Desktop (macOS) and probes again | 0 if a container starts |
| `test` | copies the tree in, builds it, runs pytest, sorts failures against [`known-failures.txt`](known-failures.txt) | 1 if a failure is not listed, or the run did not finish |
| `compare` | runs the tree's tests, then runs each failure again on a main checkout in the same image | 1 if a failure is the branch's only, or a run did not finish |
| `shell` | an interactive shell, the tree copied to `/src` | the shell's |
| `bng2` | runs BNG2.pl 2.9.3 on a `.bngl` in the BioNetGen image, from the model's own directory (BNG2.pl reads a relative path, such as `readFile`'s, from where it runs): the model's git checkout (or its directory, or `--root`) mounted read-only, the files BNG2.pl writes and its log (`<model>.bng2.log`) in `--out` (default `bng2-out/<model>`); `--args` passes more arguments | BNG2.pl's |
| `clean` | lists the cache volumes and images this tool makes, with their sizes, and removes the caches (`--images`: the images too). Volumes and images of other names are left alone | 1 if Docker refuses one, such as a volume a running container uses |

Flags shared by every command but `bng2` and `clean` (which take `--dry-run` and their own):

| Flag | Default | Meaning |
|---|---|---|
| `--kind` | `debian` | `debian`, `ubuntu` or `bionetgen`, the images a tree is tested in; for `build` and `probe` also `bngsim` and `bngsim-jupyter`, the images that [run bngsim](#run-bngsim) |
| `--arch` | `amd64` | `amd64` or `arm64` |
| `--dry-run` | off | print each command; run none |

And by `test` and `compare`:

| Flag | Default | Meaning |
|---|---|---|
| `--tree` | `.` | the bngsim tree to test |
| `--main` | `--remote`'s main, fetched | (`compare`) a checkout of bngsim's main. Left out, `compare` reruns on main as fetched now; with `--merge-main`, on the very main the branch was merged with, so a failure that main's newer commits cause is not read as the branch's. A `--main` at another commit than the one merged with is warned of |
| `--tests` | `python/tests` | test files, ids, or quoted glob patterns, expanded in the tree. A pattern that matches no file, or a file not in the tree, stops the run before the build (unquoted, zsh drops the whole command on a pattern that matches nothing) |
| `--tests-from` | none | a file of the same, one a line, `#` comments allowed; added after `--tests`, each target once. `-` reads them from stdin |
| `--workers` | 3 | pytest-xdist workers |
| `--build-jobs` | 2 | compiles at once (see [Troubleshooting](#troubleshooting)) |
| `--memory` | `10g` | the container's memory limit |
| `--no-ccache` | off | build without the compiler cache |
| `--out` | `docker-check/` | where `build.log`, `pytest.log` and `docker.log` go (`compare`: `branch/` and `main/` under it) |
| `--timeout` | 5400 | seconds for each run; one that outlasts it is stopped, container and all, and the command exits 1 (so does Ctrl-C) |
| `--image` | the `--kind` / `--arch` image | run another tag, such as `:candidate` |
| `--known` | `known-failures.txt` | (`test` only) the standing failures |
| `--fail-on-stale` | off | (`test` only) exit 1 when a standing failure passed, so the list is kept true |
| `--pr` | off | test this pull request's head (`refs/pull/N/head`), fetched from `--remote`; also `shell` |
| `--merge-main` | off | test the commit (the tree's, or the pull request's) merged with `--remote`'s main; also `shell` |
| `--uncommitted` | off | with `--merge-main`: carry the tree's uncommitted edits, deletions and untracked files (not ignored ones) onto the merge; changes that do not apply to it stop the run |
| `--remote` | `origin` | where `--pr` and `--merge-main` fetch from |
| `--repo-url` | `https://github.com/lanl/bngsim` | with `--pr` and no bngsim checkout at `--tree`: the repository to clone (partially, in a scratch directory, removed afterwards), so `--pr` works from anywhere |

A run says what it tested, on the console and in `docker.log`: `testing <sha>` for a clean checkout (the line bngsim-preflights' gate reads to tell a run of HEAD's code), or, where the tree has uncommitted work, which the copy carries in, `testing the tree at <sha> with N uncommitted change(s) (git status), not a commit`. `--pr` and `--merge-main` name the commit they made.


With `--pr` or `--merge-main` the run tests a commit, not the tree as it stands: the commit is checked out in a worktree of the tree's repository, in a scratch directory, and removed afterwards. Every file the commit tracks is there (a checkout that has deleted or not yet made a file, such as `uv.lock`, still tests with it, unless `--uncommitted` carries the deletion in), and uncommitted changes are not unless `--uncommitted` carries them in (a warning says when the tree has some). The fetches go to `refs/bngsim-docker/`, so the tree's own branches and `origin/*` do not move. A merge that conflicts stops the run and names the files.

**Before you say a branch passes, test it merged with main** (`--merge-main`): two branches that each pass alone can fail together, as when each adds a case to a count a test pins. CI tests a pull request merged with main; this is the same run, locally.

### `test` and `compare`, side by side

| | `test` | `compare` |
|---|---|---|
| Knows a failure is not the tree's from | the list in `known-failures.txt` | running it again on main, now |
| Runs | the tree once | the tree, then only its failures on main |
| Needs | nothing else | a checkout of main |
| Goes stale | when main gains or fixes a standing failure | never |
| Best for | a quick check | the final word before a pull request |

**Before you write "as on main" in a pull request**, or repeat a reviewer's, run `compare`: it reruns each of the branch's failures on main in the same image, so the sentence comes with the run that backs it. A reviewer can re-run that claim, so it is worth running first.

## Settings

The CLI and Compose both run [`scripts/container-test.sh`](scripts/container-test.sh), which reads these from the environment:

| Variable | Default | Meaning |
|---|---|---|
| `WORKERS` | 3 | pytest-xdist workers |
| `BUILD_JOBS` | 2 | compiles at once (`CMAKE_BUILD_PARALLEL_LEVEL`) |
| `BNGSIM_EXTRA` | `test` (`dev` in the Ubuntu image) | the extra `uv sync` installs |
| `HOST_UID`, `HOST_GID` | unset (the CLI sets them) | the container starts as root and builds and tests as an ordinary user, `bngsim`; on the way out it hands `/src` and `/out` back to this user, so the caller can delete them |
| `BNGSIM_TEST_AS_ROOT` | unset | set, the build and the tests run as root, as they did before; the tests that expect a read-only file to refuse a write fail there |
| `BNGSIM_TREE` | none | (Compose only) the tree to mount at `/tree` |

## Compose

```bash
docker compose build linux-amd64 && docker compose build linux-bionetgen
docker compose build linux-ubuntu linux-arm64
BNGSIM_TREE=~/work/bngsim docker compose run --rm suite
BNGSIM_TREE=~/work/bngsim docker compose run --rm suite python/tests/test_x.py
BNGSIM_TREE=~/work/bngsim docker compose run --rm suite-ubuntu
BNGSIM_TREE=~/work/bngsim docker compose run --rm suite-bionetgen
BNGSIM_TREE=~/work/bngsim docker compose run --rm shell
```

| Service | Image | Does |
|---|---|---|
| `linux-amd64`, `linux-arm64`, `linux-ubuntu`, `linux-bionetgen` | the image of that name | build only (profile `build`) |
| `suite` | `bngsim-linux-amd64` | the tree's tests |
| `suite-arm64` | `bngsim-linux-arm64` | the same, on arm64 |
| `suite-ubuntu` | `bngsim-linux-ubuntu` | the same, as CI |
| `suite-bionetgen` | `bngsim-linux-bionetgen` | the same, with BNG2.pl |
| `shell` | `bngsim-linux-amd64` | a shell, the tree copied to `/src` |

Logs go to `./out`, and a `suite` run exits with pytest's status. Compose does not sort failures; use the CLI's `test` or `compare` for that.

## The compiler cache

Every run builds bngsim from scratch inside the container, since the tree's own build is the host's. A run compiles through ccache into a Docker volume, one per image, so the next run of the same tree, or of a branch and its main, recompiles only what changed.

| | Time to build and run one test file | Compiles from the cache |
|---|---|---|
| First run (cold cache) | 483 s | none |
| Second run, same tree | 90 s | 152 of 153 |
| Ubuntu image, second run | | 150 of 248 (the `dev` extra builds more, and some of it is not cached) |

Measured on an Apple Silicon Mac, `bngsim-linux-amd64` under emulation, bngsim main, one test file. Most of the 90 s left is downloading and installing the Python dependencies. The cache for a full build is about 30 MB compressed.

| Volume | Used by |
|---|---|
| `bngsim-ccache-debian-amd64` | `--kind debian`, `suite` |
| `bngsim-ccache-debian-arm64` | `--arch arm64`, `suite-arm64` |
| `bngsim-ccache-ubuntu-amd64` | `--kind ubuntu`, `suite-ubuntu` |
| `bngsim-ccache-bionetgen-amd64` | `--kind bionetgen`, `suite-bionetgen` |

The CLI and Compose use the same names, so they fill the same cache. The images' compilers differ, so each has its own. `--no-ccache` builds without it. `docker volume rm bngsim-ccache-debian-amd64` empties one, `clean` empties them all, and the cache caps itself at 3 GB.

## Failures that are the container's

**On arm64**, antimony has no Linux aarch64 wheel, so the Debian image builds it from source ([`scripts/build-antimony.sh`](scripts/build-antimony.sh), at the version bngsim's `uv.lock` pins) and installs it after `uv sync`; `build.log` says so (`arm64: antimony 3.2.1, built from source in the image`). An arm64 image built before that has no antimony, and every test that loads an Antimony model fails in it: `test` reads each failure's message from pytest's JUnit XML and, on an arm64 image only, reports a failure whose error is antimony missing as `needs antimony`, not as the tree's (and `compare` does not rerun it on main, where it would fail alike); a test that fails for any other reason still counts. Rebuild the image to run those tests.

A handful of tests fail in these containers on bngsim's main too. [`known-failures.txt`](known-failures.txt) lists them, each with its reason, so a red `test` run says at once whether it is the tree:

| Test | Fails in | Why it fails there |
|---|---|---|
| `test_codegen_compile_reaping.py::test_a_compiler_that_cannot_be_started_raises_as_popen_did` | an amd64 image **emulated** (on an Apple Silicon host) | under x86-64 emulation `os.posix_spawnp` does not report a missing program (the child exits 127), so bngsim's compile supervisor raises no `FileNotFoundError`. The same glibc raises it natively: on the arm64 image and CI's x86 runners the test passes |
| `test_codegen_toolchain_verdict.py::test_a_compiler_that_cannot_start_is_a_verdict_said_once` (`[by-path]`, `[on-path]`) | the same | the same cause: a program that cannot start raises no `FileNotFoundError`, so the toolchain verdict reads it as a build failure |
| `test_codegen_toolchain_verdict.py::test_a_relative_cc_a_sharded_build_cannot_find_refuses_no_other_model` (`[relative-cc]`, `[relative-path-entry]`) | the same | the same cause |
| `test_run_tests_sh.py::test_the_script_itself_runs_walk_up_dependent_tests_green` | Debian, BioNetGen | the optional extras are not installed (jax, diffrax, roadrunner, vivarium-core); it passes on the Ubuntu image, which installs the `dev` extra |

Measured on bngsim main: the Debian image, 4 failed and 79 passed on these files and a few others (the full suite, in the image `linux_check.py` ran before this repository: the same 4 failed, 19,932 passed); the Ubuntu image, 4 failed and 88 passed before its RoadRunner fix, then that file 22 passed. A fourth, `test_vendor_script_git_cwd.py`, failed in every image because the tree is copied without `.git`; the script now makes the copy a Git checkout before the build, committing exactly the files the host's checkout tracks (the CLI lists them), so the build stamps a commit and the tests that ask git what is tracked read what they do on the host. A tree from no checkout is left without `.git`, and those tests skip.

An entry fails in every image unless it names the ones it fails in, as `images=debian,bionetgen` after the id; `emulated-only` limits it to a run whose image is emulated (the CLI compares `docker info`'s architecture with `--arch`, and says so on the report's first line):

```
python/tests/test_run_tests_sh.py::test_the_script_itself_runs_walk_up_dependent_tests_green images=debian,bionetgen  # why
```

In an image it does not name, its failure is the tree's. `test` also says when a listed test **passed** in this image (pytest runs with `-rfEp`, so the log names every passed id): a line `STALE: <id> ... delete its line, or narrow it with images=... or emulated-only`. That is how the list hears that main fixed one. A test the run skipped or did not select is not reported. Add a line when main shows a new failure here. `compare` needs no list at all.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `WARNING: … was built from an older images/Dockerfile` (or `carries no copy of`) | each image keeps a copy of the Dockerfiles it was built from in `/etc/bngsim-docker`, and `test` and `compare` compare it with this repository's. An image built before a change, such as ccache, runs without it | rebuild as the warning says; only the layers after the change are rebuilt. The run goes on either way |
| `docker info` works, but no container ever starts | Docker Desktop on macOS after an update | `doctor`: it quits Docker Desktop by its full name (`quit app "Docker Desktop"`; "Docker" does not do it), stops `com.docker.backend`, opens it again, and probes |
| `Killed signal terminated program cc1plus` | ExprTk's translation unit (`src/expression.cpp`) alone takes several GB; three at once overran Docker Desktop's default 8 GB VM | keep `--build-jobs 2`; raise it only with the VM's memory, and run one bngsim build at a time |
| BNG2.pl tests fail when run from another directory | a relative `BNGPATH` | the BioNetGen image sets an absolute one; keep it absolute if you override it |
| RoadRunner: `libpython3.12.so.1.0: cannot open shared object file` | uv's Python is not on the loader path, and bngsim's fix (`ci/libpython_on_loader_path.sh`) writes to `$GITHUB_ENV`, which only GitHub Actions reads | fixed: the script gives it one and reads `LD_LIBRARY_PATH` back |
| `PermissionError` deleting the scratch copy (Linux host) | the container builds as its own user, so the `.venv` it built is not the caller's | fixed: the CLI passes `HOST_UID`/`HOST_GID` and the script hands its files back; with Compose, pass them yourself |
| `no bngsim tree at /tree (set BNGSIM_TREE)` | Compose run without `BNGSIM_TREE` | `BNGSIM_TREE=~/work/bngsim docker compose run --rm suite` |
| `no pytest summary (see build.log)` | the build failed before pytest started | read `--out/build.log`; its last 50 lines are printed too |
| `arm64: installing without antimony` in `build.log` | the arm64 image predates its antimony build (antimony has no Linux aarch64 wheel) | rebuild it: `python bngsim_docker.py build --arch arm64`, or pull `montanamendy/bngsim-linux:test` again |
| `uv.lock pins X` after `arm64: antimony Y` in `build.log` | the tree's lock moved to another antimony than the image built | usually harmless (antimony's API is stable); for an exact match, set `ARG ANTIMONY_VERSION` in `images/Dockerfile` to X and rebuild |
| The amd64 run is very slow on a Mac | x86-64 is emulated on Apple Silicon | let the cache warm (see above), or use `--arch arm64`, which runs the same suite natively |
| The run fails with "exec format error" | the image was built for another platform | build with the same `--arch` you run with |

## What is in the repository

| Path | What it is |
|---|---|
| [`bngsim_docker.py`](bngsim_docker.py) | the CLI (standard library only) |
| [`scripts/container-test.sh`](scripts/container-test.sh) | what runs in the container: copy, build, test; shared by the CLI and Compose |
| [`scripts/build-antimony.sh`](scripts/build-antimony.sh) | builds antimony from source for arm64, where PyPI has no wheel; the Debian and bngsim images run it |
| [`scripts/bngsim-test`](scripts/bngsim-test) | in the test images: fetch bngsim from GitHub, build it, run its tests, in one command |
| [`scripts/bng2`](scripts/bng2), [`scripts/bngsim-vs-bng2`](scripts/bngsim-vs-bng2) | in the bngsim images: BNG2.pl, and a model through BNG2.pl and bngsim, compared |
| [`scripts/fetch-bionetgen.py`](scripts/fetch-bionetgen.py) | downloads BioNetGen's release for the images that carry it, checked against its sha256 |
| [`scripts/scan-image.sh`](scripts/scan-image.sh) | scans an image with Trivy and writes the report the publish job shows |
| [`images/`](images) | the four Dockerfiles: the three test images, and `Dockerfile.bngsim` for the bngsim and jupyter images |
| [`images/examples`](images/examples) | what the bngsim images carry in `/examples`: `run.py`, the tour, four lessons for a class, each a notebook and its BNGL model, and twelve published models from BNGL-Models (`models/`) |
| [`binder/Dockerfile`](binder/Dockerfile) | what mybinder.org builds for the browser link, on the jupyter image |
| [`compose.yaml`](compose.yaml) | build and run services, and the named cache volumes |
| [`known-failures.txt`](known-failures.txt) | the standing failures, each with its reason |
| [`tests/`](tests) | the repository's own tests |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`publish.yml`](.github/workflows/publish.yml) | CI, and the job that publishes the images |

## Tests and CI

```bash
python -m pip install pytest
python -m pytest -q tests                                            # no image needed
BNGSIM_DOCKER_IMAGE=bngsim-linux-amd64:latest python -m pytest -q tests/test_container.py
BNGSIM_DOCKER_IMAGE=bngsim-linux-ubuntu:latest python -m pytest -q tests/test_container.py
BNGSIM_DOCKER_IMAGE=bngsim-linux-bionetgen:latest python -m pytest -q tests/test_container.py
```

| File | Checks | Needs |
|---|---|---|
| `tests/test_cli.py` | the commands the CLI runs (pure functions and `--dry-run`), how it reads a pytest run, how `test` sorts failures and how `compare` decides, with the runs stood in for | nothing |
| `tests/test_checkout.py` | `--pr` and `--merge-main` against real git repositories (a stand-in remote with a pull request's ref, and a clone): the merge, a conflict, the worktree removed even when the run fails, the tree's refs left alone; and `bng2`'s command | git |
| `tests/test_images.py` | every version pinned exactly; BioNetGen's sha256; `BNGPATH` absolute; the Ubuntu image set up as CI; Compose naming the images and volumes the CLI uses; the lessons and the published models, each with its file, and the models' license and credit | Docker Compose, for the Compose checks |
| `tests/test_container.py` | inside a built image: the architecture, the pinned Python and uv, the toolchain, ccache, KLU, the script's refusal of a missing tree, and BNG2.pl, run_network and NFsim | a built image |
| `tests/test_bngsim_image.py` | inside the bngsim and jupyter images: BNGL, SBML and Antimony models against their exact solutions, an SSA run with its seed, a model compiled by the image's user and by another, the examples, the tour and the lessons, the published models against BioNetGen's reference results, `bng2` and `bngsim-vs-bng2` | the built images (`BNGSIM_RUN_IMAGE`, `BNGSIM_JUPYTER_IMAGE`) |

| CI job | Runs on | Does |
|---|---|---|
| tests and lint | ubuntu-latest | the tests above, ruff, shellcheck, hadolint |
| build the images, check inside them | ubuntu-latest | builds the Debian, Ubuntu and BioNetGen images and runs `test_container.py` in each; builds the bngsim and jupyter images and runs `test_bngsim_image.py` |
| bngsim main, the whole suite (weekly) | ubuntu-latest | weekly and on demand: all of bngsim's suite on main in the Debian image, on native x86-64, with `--fail-on-stale`, so a new failure or a standing one that passed fails the job |
| the arm64 image | ubuntu-24.04-arm | builds the arm64 Debian, bngsim and jupyter images and checks inside them |
| publish (`publish.yml`) | ubuntu-latest, ubuntu-24.04-arm | on a Dockerfile change on main, weekly (`--fresh`), daily for a new bngsim release, and on demand (a release named in `bngsim_version` too): builds with an SBOM and provenance (`--attest`), checks inside, scans, pushes to Docker Hub, makes the multi-architecture, series and fixed tags, and checks every tag's source label and attestations |
| bngsim main, built and tested in the image | ubuntu-latest | builds bngsim's main through the CLI and runs a few of its test files; also weekly, as main moves |

## Requirements

Docker (Docker Desktop on macOS), and Python 3.10 or newer for the CLI, which uses the standard library only. On Apple Silicon the amd64 images run under emulation: a cold build of bngsim there takes about 8 minutes, and 1.5 with a warm cache.
