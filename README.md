# APEX-PDS-Sim — DUNE FD3 Light Trapper (X-Arapuca-like) Simulation

A Geant4 / [ratpac-two](https://github.com/rat-pac/ratpac-two) optical
simulation of a PTP-coated light trapper (X-Arapuca-like) for the DUNE FD3
detector.

---

## For new students: read this first

This project is **small** — it is just the `apexpds` executable plus geometry and
material files. All of the heavy physics machinery lives in three external
packages that you must install *before* you can build APEX-PDS-Sim:

```
        ROOT  ─┐
               ├─►  ratpac-two  ─►  APEX-PDS-Sim  (this repo)
     Geant4  ─┘
```

- **ROOT** — CERN data-analysis framework (histograms, the `.root` files).
- **Geant4** — the particle/optical-photon transport engine.
- **ratpac-two** — a simulation framework built on top of ROOT + Geant4.
  APEX-PDS-Sim is an "experiment" that plugs into it.

None of these are stored in this git repository, and you should **never**
commit them here — they are hundreds of MB to GB in size and are installed
separately on each machine. This repo only contains *our* code and geometry;
CMake finds ROOT/Geant4/ratpac on your system at build time.

So the work is done in two stages:

1. **Install the dependencies** (ROOT + Geant4 + ratpac-two). This is the
   slow, one-time part — budget **1–3 hours** of mostly-unattended compiling.
2. **Build APEX-PDS-Sim** (this repo). This takes **under a minute**.

> **Shortcut for the impatient:** ratpac-two publishes a ready-made container
> image with every dependency already built. If you have Docker or
> Apptainer/Singularity, see [Option B](#option-b-container-fastest-no-compiling)
> — you skip stage 1 entirely.

---

## Prerequisites (system packages)

Tested on **Debian 12 / Ubuntu 22.04+**. You need a C++17 compiler, CMake
≥ 3.22, git, and Python 3, plus the libraries ROOT and Geant4 expect. On
Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y \
    build-essential cmake git python3 python3-pip \
    libx11-dev libxpm-dev libxft-dev libxext-dev \
    libssl-dev libgl1-mesa-dev libglu1-mesa-dev \
    qtbase5-dev libqt5opengl5-dev \
    libexpat1-dev libxerces-c-dev
```

(`qtbase5-dev` matters: APEX-PDS-Sim's CMake asks Geant4 for its **Qt** component so
the visualizer works. If you build Geant4 yourself, enable Qt support.)

On macOS use Homebrew (`brew install cmake qt xerces-c`) and Xcode command-line
tools; the rest of the flow is the same.

---

## Stage 1 — Install the dependencies

### Option A — `ratpac-setup` (recommended)

The ratpac-two team maintains a single script,
[**ratpac-setup**](https://github.com/rat-pac/ratpac-setup), that downloads and
compiles **cmake, ROOT, Geant4, and ratpac-two** into one self-contained
directory. This is the most reliable way to get a matching set of versions and
is what you should use unless you have a reason not to.

```bash
# Pick a location with a few GB free, e.g. your home directory
cd ~
git clone https://github.com/rat-pac/ratpac-setup.git
cd ratpac-setup

# Follow the instructions in that repo's README to run the build.
# It will compile ROOT and Geant4 from source — expect 1–3 hours.
```

> ⚠️ **Follow ratpac-setup's own README for the exact build command and
> flags** — they change over time, and that repo is the authoritative source.
> Do not copy a command from here and assume it is current.

When it finishes it produces an environment script (an `env.sh` /
`ratpac.sh`-style file). **Every time you open a new terminal** to work on the
simulation, you must `source` it so that `root-config`, `geant4-config`, and
ratpac are on your `PATH`:

```bash
source ~/ratpac-setup/env.sh      # exact name/path is printed at the end of the build
```

Verify the dependencies are visible before moving on:

```bash
root-config --version       # expect 6.2x or newer
geant4-config --version     # expect 11.0 or newer
echo "$RATROOT"             # should point at your ratpac-two install
```

### Option B — Container (fastest, no compiling)

If you have Docker or Apptainer/Singularity, pull the prebuilt image — ROOT,
Geant4, and ratpac-two are already inside:

```bash
# Apptainer / Singularity (common on HPC clusters)
apptainer pull ratpac2.sif docker://ratpac/ratpac-two:main
apptainer run ratpac2.sif        # drops you into a shell with everything set up
```

Then clone APEX-PDS-Sim inside the container and jump to [Stage 2](#stage-2--build-apex-pds-sim).

### Option C — Manual install

Only if you know what you're doing: install ROOT, Geant4 (with Qt), and cmake
yourself, build ratpac-two per its
[README](https://github.com/rat-pac/ratpac-two#installation), and `source` its
`ratpac.sh`. The version combination known to work with this code is in the
[Versions](#versions) table below.

---

## Stage 2 — Build APEX-PDS-Sim

Once the dependencies are installed **and their environment is sourced in your
current terminal**, building this repo is one command:

```bash
git clone https://github.com/jayhyunjo/APEX-PDS-Sim.git
cd APEX-PDS-Sim
make
```

`make` runs CMake to configure the project, compiles it into `build/`, and
installs the `apexpds` executable and data files into `install/`. Both `build/` and
`install/` are git-ignored — they are yours to delete and rebuild anytime.

If it fails, the first thing to check is that the dependency environment is
sourced (`echo $RATROOT` should be non-empty). See
[Troubleshooting](#troubleshooting).

To rebuild after editing the code, just run `make` again. To start completely
clean:

```bash
make clean && make
```

---

## Stage 3 — Set up the runtime environment and run

`make` generates `install/bin/apexpds.sh`, which points the simulation at
this repo's data (geometry, materials) and adds the `apexpds` executable to
your `PATH`. Source it (in addition to the ratpac environment from Stage 1):

```bash
source install/bin/apexpds.sh
```

Now run the simulation. The `apexpds` executable takes a macro file:

```bash
apexpds ptp.mac             # run the simulation in batch mode
apexpds --vis vis.mac       # open the interactive 3-D visualizer (polished geometry)
apexpds --vis vis_ground.mac  # same, for the ground-finish geometry
```

Output is written to a `.root` file (see the `/rat/procset` lines inside the
`.mac` files for the exact name). These `.root` outputs are git-ignored and
should not be committed.

> **Tip:** put both `source` lines in a shell function or alias so you don't
> retype them, e.g. in your `~/.bashrc`:
> ```bash
> alias apexenv='source ~/ratpac-setup/env.sh && source ~/APEX-PDS-Sim/install/bin/apexpds.sh'
> ```
> (adjust the two paths to match where you installed things).

---

## What's in this repo

| Path            | What it is                                                        |
|-----------------|-------------------------------------------------------------------|
| `src/`          | C++ source — the `apexpds` executable and the `PTP` library       |
| `ratdb/`        | ratpac database files: geometry (`ratdb/Ptp/*.geo`), materials, optics. **This is where the detector is defined.** |
| `*.mac`         | Geant4/rat macro files that drive a run (`ptp.mac`, `vis*.mac`)    |
| `examples/`     | Small C++/Python examples for reading the output `.root` files    |
| `plotter/`      | ROOT/Python scripts for making plots from the output              |
| `config/`       | Templates CMake fills in (`apexpds.sh`, `Config.hh`)               |
| `CMakeLists.txt`, `Makefile` | Build configuration                                  |
| `build/`, `install/` | Generated by `make` — **git-ignored**, safe to delete       |

To change the detector geometry or materials, edit the files under `ratdb/` and
re-run — no recompile of C++ needed for geometry/material changes.

---


## Working on more than one machine

`/home` is shared over NFS between `aswork` and `wcgpu1`, but a CMake cache
stores absolute paths to ROOT, Geant4 and the system libraries, and those
differ per host. A single `build/` therefore gets corrupted by whichever
machine configured it last, and the binary it produces links that machine's
libraries. `make` now uses `build-$(hostname -s)` and
`install-$(hostname -s)`, and symlinks `install` to the current host's tree
so `source install/bin/apexpds.sh` is unchanged.

Per-host notes:

| | aswork | wcgpu1 |
|---|---|---|
| ROOT | `/usr/local` | `~/root-install` |
| xerces-c / Qt5 dev | installed | **missing** |
| cores | 20 | 64 (+ 2x RTX 4090, unused — the stack is CPU-only) |

On `wcgpu1` a **fresh `cmake` configure fails**: Geant4 was built with GDML
and Qt, so its config requires XercesC and Qt5, and neither dev package is
installed there. Incremental C++ builds work once a tree is configured.
To configure cleanly on `wcgpu1`, ask for `libxerces-c-dev` and
`qtbase5-dev`, or point CMake at copies in `~/miniforge3` — but note that
mixing a conda-built xerces with a system-built Geant4 risks an ABI
mismatch, so the system packages are the safer route.

`~/compat-lib/` holds symlinks (`libQt5*.so`, `libxerces-c.so`, `libXmu.so`)
from the `-dev` names to the versioned runtime libraries that *are* present
on `wcgpu1`; the linker needs those names even though the runtime libraries
exist.

### The conda trap (bit us twice on `aswork`)

`~/miniforge3/bin` sits ahead of `/usr/bin` on `PATH` and ships both a
compiler and a ROOT. Neither is the one this project builds against, and
both fail late and confusingly:

| picked up | symptom |
|---|---|
| `miniforge3/bin/c++` (gcc 14) | `libstdc++.so: undefined reference to dladdr@GLIBC_2.2.5` — CMake can't compile its test program |
| `miniforge3/bin/root-config` (ROOT 6.38) | configures fine, then a wall of `undefined reference` to `TF1`/`TChain`/`Minuit2` symbols at link |

The ROOT one is the nastier of the two: it is *not* a missing library.
ratpac-two was built against `/usr/local` ROOT 6.30.04, so `libRATPAC.so`
needs 6.30 symbols that simply do not exist in 6.38.

`make` now pins both by absolute path — `/usr/bin/c++`, `/usr/bin/cc`,
and `-DROOT_DIR=/usr/local/cmake` (which also flips `CMakeLists.txt` to
`NO_DEFAULT_PATH`, so `PATH` stops mattering for ROOT entirely). Override
on a host where these live elsewhere:

```bash
make cxx_compiler=/path/to/c++ cc_compiler=/path/to/cc root_directory=/path/to/rootcmake
```

Note the variables are *not* called `CXX`/`CC`: make predefines those
(`g++`, `cc`) with origin `default`, which `?=` will not overwrite — the
pin would silently do nothing and the bare names would resolve back
through `PATH`.

## Versions

External packages are **not** included in this repository. The combination
this code was developed and tested against:

| Package                                              | Version                     |
|------------------------------------------------------|-----------------------------|
| ROOT                                                 | 6.30.04 (`/usr/local` on aswork, `~/root-install` on wcgpu1) |
| Geant4                                               | 11.2.1 (built with Qt)      |
| [ratpac-two](https://github.com/rat-pac/ratpac-two)  | 2.3.0 (commit `27966eb`)    |
| CMake                                                | ≥ 3.22                      |

Nearby versions generally work (ratpac-two needs ROOT ≥ 6.25, Geant4 ≥ 11.0),
but the above set is known-good.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---------|--------------------|
| `Could NOT find ROOT` / `Geant4` / `Ratpac` during `make` | The dependency environment isn't sourced in this terminal. `source` your ratpac-setup env script (Stage 1), confirm with `echo $RATROOT`, then `make` again. |
| `Could not find a package configuration file provided by "Geant4" ... COMPONENTS qt` | Your Geant4 was built without Qt. Rebuild Geant4/ratpac-setup with Qt enabled, and install `qtbase5-dev` (Stage 0). |
| `apexpds: command not found` | You didn't `source install/bin/apexpds.sh` (Stage 3), or `make` didn't finish. |
| Visualizer window doesn't open / OpenGL errors over SSH | You need X-forwarding (`ssh -X`) or a local display; the Qt/OpenGL visualizer needs a graphical session. Batch runs (`apexpds ptp.mac`) don't. |
| `apexpds: error while loading shared libraries: libCore.so` | ROOT isn't on the runtime path. On `aswork` it is `/usr/local/lib`; a second copy of the same 6.30.04 lives at `~/root-install/lib` and is what `wcgpu1` uses. Add whichever the binary was linked against: `ldd install/bin/apexpds \| grep libCore` tells you. |
| `error while loading shared libraries: libRAT...` | The ratpac environment isn't sourced, or `LD_LIBRARY_PATH` was reset. Re-source Stage 1 + Stage 3. |
| `c++ ... is not able to compile a simple test program` / `libstdc++.so: undefined reference to dladdr@GLIBC` | A conda/miniforge compiler is shadowing the system one. This project must be built with the **system** toolchain (the same one ratpac-two used). Put the system paths first for the build only: `export PATH=/usr/local/bin:/usr/bin:/bin` before `make`. Analysis scripts that need `uproot` still use the miniforge Python — that's fine, it's only the *build* that must avoid conda. |
| `undefined reference to TFormula::...` / `ROOT::Minuit2::...` when linking | A conda ROOT (6.38) is being mixed with the ROOT ratpac-two was built against (6.30.04) — `libRATPAC.so` needs symbols 6.38 dropped. `make` pins `ROOT_DIR` to defend against this, so if you see it, something overrode the pin: check `grep ROOT_DIR build-$(hostname -s)/CMakeCache.txt`. See "The conda trap" above. |
| `CMakeCache.txt directory ... is different than the directory ... where CMakeCache.txt was created` | You moved or renamed the project directory. Run `make clean && make`; the cache stores absolute paths. |
| Build succeeds but you edited `ratdb/*.geo` and see no change | Geometry is read at run time from this repo's `ratdb/`. Make sure `install/bin/apexpds.sh` is sourced so `APEXPDSDATA` points here; you do **not** need to rebuild for `ratdb` edits. |

If you're stuck, the ratpac-two [docs](https://ratpac.readthedocs.io) and its
[README](https://github.com/rat-pac/ratpac-two) cover the dependency side; open
an issue on this repo for APEX-PDS-Sim-specific problems.
