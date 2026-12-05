#!/usr/bin/env python3
"""Run kit: take a clean Linux machine through the whole modelling re-run, step by step.

    ON THE MACHINE THAT HAS THE PROJECT
        python3 run_kit.py pack                  # writes antenna-run-kit-<commit>.tar.gz

    ON THE MACHINE THAT WILL DO THE COMPUTING
        tar xf antenna-run-kit-<commit>.tar.gz && cd antenna-run-kit-<commit>
        python3 run_kit.py                       # start, or resume, from wherever it stopped
        python3 run_kit.py status                # what is done, what is running, what is left
        python3 run_kit.py pack-results          # the databases, logs and test report, to carry back

    BACK ON THE FIRST MACHINE
        python3 run_kit.py import-results results-<commit>.tar

Run it again after ANY stop (Ctrl-C, closed terminal, power cut, reboot): each step is recorded in work/state.json and
skipped once done; each model is keyed by its inputs and the engine code, and is never run twice.

Design and its review: docs/superpowers/specs/2026-11-14-remote-run-kit.md, docs/audit/2026-11-14-run-kit-review.md.
The kit needs only the Python standard library; everything else it installs into work/venv.

It runs straight through every sweep without asking anything, and stops only on a failed test. Everything it needs
is in the kit (the engine's sources and the Python packages as wheels); the internet is used only if a bundled wheel
does not fit this machine's Python. A missing compiler or Python headers are system packages: it prints the one
command that installs them.

Options:  --cores N     CPU cores to use, one model per core, in every stage (default: all but two; --workers N is
                        the same). To change it mid-run: Ctrl-C, then start again with another number.
          --ask         (stop and ask after the sample run, and on a different-build warning)
          --redo STEP   --stop-after STEP   --yes (run the system package install it proposes without asking)
          --nice (lowest CPU and disk priority)
          --rehearse N  (a REHEARSAL, to prove the kit before it travels: only N jobs of each job list and a sample of
                         the vertical grid. Its work directory is marked and its results cannot be imported.)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import sysconfig
import tarfile
import time

KIT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(KIT, "work")
PROJECT = os.path.join(WORK, "project")
VENV_PY = os.path.join(WORK, "venv", "bin", "python")
STATE = os.path.join(WORK, "state.json")
LOG = os.path.join(WORK, "run.log")

# ---- pins ---------------------------------------------------------------------------------------------------------
# The engine. PyPI's PyNEC 2.3.4 carries three Sommerfeld-ground defects (tools/pynec_pin.py); only these sources do not.
ENGINE = {"necpp": "8b328ada2355700ee4fd37cde44c0e5d7d2a41ac", "python-necpp": "c1570f575c6f37048e7dd6ab23e99b12b9845e8f"}
PIP = ["numpy==2.5.2", "openpyxl==3.1.5", "setuptools", "wheel", "swig==4.5.0"]
CANARY, CANARY_TOL = 43.6172, 0.05               # tools/pynec_pin.py: 43.6172 fixed, 40.7996 unfixed
PROJECT_PATHS = ["sweep", "tools"]                # what the bundle carries (no documents, sources or databases)
MIN_PY, MIN_DISK_GB, MIN_RAM_GB = (3, 11), 40, 8

# ---- test settings. Numbers are the RF review's (docs/audit/2026-11-14-run-kit-review.md); kit/bounds.json and
# kit/reference_set.json, when present, override the limits below by their ids. ------------------------------------
REF_PASS = {"R": 2e-5, "X": 2e-5, "gain": 1e-4, "agt_dB": 1e-5, "whip_ft": 1e-5, "coil_uH": 1e-5, "sym_ft": 1e-5, "canary": 5e-6}
REF_STOP = {"R": 2e-3, "X": 2e-3, "gain": 1e-3, "agt_dB": 1e-3, "whip_ft": 2e-3, "coil_uH": 1e-3, "sym_ft": 2e-3, "canary": 1e-3}
DUP_EVERY = 500          # one finished model in this many is run again and compared exactly. The review would cut this
                         # (it only sees faults above about 0.5 % of models); kept as a 0.2 % tripwire for failing hardware.
BACKUP_HOURS = 4         # a consistent copy of the database this often and at the end of every stage. The review would
                         # cut timed backups (SQLite's log already survives a crash); kept, sparsely, against a failing disk.
STALL_MIN = 20           # minutes without one finished model before the run pauses
WINDOW = 500             # models per monitoring window
HARD_FEW, HARD_SHARE = 25, 0.005   # a stop-limit breach is recorded and the run goes on; the run pauses only when there
                                  # are more than HARD_FEW of them AND they pass HARD_SHARE of the models done (a systematic
                                  # fault, not an outlier). Every breach is listed at the end and fails T6 for a person to read.
MAX_NOT_OK = 0.05        # share of a window that may fail to solve before the run pauses (B42)
LIMITS = {               # id: (lo, hi). "stop" pauses the run; "warn" is counted and reported.
    "B02": (None, -100.0), "B03": (0.0, 1e-6), "B06": (None, 7.5),
    "B07": (-12.0, 3.5), "B08": (-6.0, 4.0), "B09": (-24.0, {"80 m": 1.0, "60 m": 1.5, "40 m": 1.8}),
    "B10": (None, 0.0), "B12": (-1.0, 1.0), "B13": (-0.3, 0.95), "B16": (0.0, 1.0), "B17": (0.005, 0.85), "B18": (None, 1.03), "B19": (None, 1.0),
    "B20": (0.0, 1e-6), "B21": (0.0, 1.0), "B23": (0.58, 1.22), "B24": (0.84, 1.02), "B25": (0.84, 1.07), "B26": (3.0, 25.0),
    "B27": (30.0, 110.0), "B28": (13.0, 95.0), "B31": (9.0, 400.0), "B32": (0.6, 49.2), "B39": (0.0, 0.2), "B40": (0.0, 0.5),
    "B14": (None, {"qw": 30, "5/8": 55, "3/4": 21, "loaded-mo3": 2.5, "loaded-base": 11}), "B42": (0.0, 5.0),
}
NOT_IN_KIT = "B04 B05 B11 B15 B22 B29 B30 B33 B34 B35 B36 B37 B38 B41 B43 B44 B45 B46 B47"   # reviewed bounds not yet coded here

# ---- the sweeps, in order. kind "vertical" is driven by the kit (monitors, duplicates, backups); "cmd" stages are the
# project's own resumable scripts, run as they are and watched from outside. ------------------------------------------
STAGES = [
    {"id": "vertical", "kind": "vertical", "db": "sweep/results.sqlite", "what": "quarter-wave, 5/8 and 3/4 wave grid"},
    {"id": "choke_check", "kind": "cmd", "cmd": ["sweep/choke_check.py"], "db": "sweep/results.sqlite", "what": "choke-check subset"},
    {"id": "convergence", "kind": "cmd", "cmd": ["sweep/convergence.py"], "db": "sweep/results.sqlite", "what": "segmentation convergence"},
    {"id": "calibrate", "kind": "cmd", "cmd": ["sweep/calibrate.py", "--workers", "{workers}"], "db": "sweep/results.sqlite", "what": "N6LF calibration"},
    {"id": "score", "kind": "cmd", "cmd": ["sweep/score.py"], "db": "sweep/results.sqlite", "what": "scoring pass"},
    {"id": "efhw_pilot", "kind": "cmd", "cmd": ["sweep/efhw_run.py", "pilot"], "db": "sweep/efhw.sqlite", "what": "EFHW pilot rows"},
    {"id": "efhw_matrix", "kind": "cmd", "cmd": ["sweep/efhw_matrix.py", "run", "/dev/stdout"], "db": "sweep/efhw_matrix.sqlite", "what": "EFHW matrix"},
    {"id": "efhw_rev", "kind": "cmd", "cmd": ["sweep/efhw_matrix_rev.py", "run", "/dev/stdout"], "db": "sweep/efhw_matrix.sqlite", "what": "EFHW revision rows"},
    {"id": "efhw_twins7", "kind": "cmd", "cmd": ["sweep/efhw_twins7.py", "run", "/dev/stdout"], "db": "sweep/efhw_matrix.sqlite", "what": "EFHW open-end twins"},
    {"id": "f58", "kind": "cmd", "cmd": ["sweep/fiveeighths_run.py", "{workers}"], "db": "sweep/efhw_matrix.sqlite", "tables": ["f58"], "what": "5/8 wave rows"},
    {"id": "efhw_cplen", "kind": "cmd", "cmd": ["sweep/efhw_cplen.py", "run", "/dev/stdout"], "db": "sweep/efhw_cplen.sqlite", "what": "counterpoise-length pilot"},
    {"id": "efhw_imp", "kind": "cmd", "cmd": ["sweep/efhw_imp.py", "run"], "db": "sweep/efhw_matrix.sqlite", "tables": ["imp"], "what": "EFHW impedance against frequency and wire length"},
    # The 5/8 wave rows again at 0.25 ft segments, in a database of their own (no reader of results.sqlite sees them).
    # Why: at the grid's 0.5 ft the 5/8 wave's feed resistance reads 4 ohm high on 10 m (74.3 against 70.3 at 0.25 ft and
    # 70.0 at 0.125 ft; sweep/convergence.py), outside the mandate's 3 ohm. Gain is converged at 0.5 ft (0.02 dB). Last, so
    # that nothing waits on it.
    # With it, at the same 0.25 ft: every 3/4 wave row, and a spread of all the other rows (every value of every axis ten
    # times on every band), which measures what the grid's segment length costs everywhere else.
    {"id": "vertical_fine", "kind": "vertical", "db": "sweep/results_fine.sqlite", "seg": 0.25, "modes": "5/8,3/4", "sample": 10,
     "what": "5/8 and 3/4 wave grid, and a spread of the rest, at 0.25 ft segments"},
]
T3_NEEDS = {"test_rendered_report_carries_the_caveat_on_every_5ft_row", "test_hygiene_report_matches_database"}   # read docs/audit reports
STEPS = ["preflight", "unpack", "venv", "engine", "tests", "pilot"] + ["run:" + s["id"] for s in STAGES] + ["output-tests"]


# =====================================================================================================================
# small helpers
# =====================================================================================================================
class Stop(SystemExit):
    pass


def say(msg=""):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}" if msg else ""
    print(line, flush=True)
    if os.path.isdir(WORK):
        with open(LOG, "a") as fh:
            fh.write(line + "\n")


def fail(msg):
    say("STOPPED: " + msg)
    raise Stop(1)


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"done": {}, "started": time.strftime("%Y-%m-%d %H:%M:%S")}


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(st, fh, indent=1)
        fh.flush(); os.fsync(fh.fileno())
    os.replace(tmp, STATE)                       # atomic: a power cut leaves the old file or the new, never half


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stop_child(p):
    """Ask a child and everything it started to stop, wait for it, and insist if it does not."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)             # a second Ctrl-C must not cut the clean-up short
    for sig, wait in ((signal.SIGINT, 90), (signal.SIGTERM, 20), (signal.SIGKILL, 5)):
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            return
        try:
            p.wait(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue


def sh(cmd, cwd=None, check=True, quiet=False, env=None, each=None):
    """Run a command, tee its output to the log. Returns (code, text)."""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
    out = []
    try:
        for line in p.stdout:
            out.append(line)
            if not quiet:
                print("    " + line.rstrip(), flush=True)
            if os.path.isdir(WORK):
                with open(LOG, "a") as fh:
                    fh.write("    " + line)
            if each:
                each()
        p.wait()
    except KeyboardInterrupt:
        stop_child(p)
        raise
    if check and p.returncode:
        fail(f"{' '.join(map(str, cmd))} exited {p.returncode}")
    return p.returncode, "".join(out)


def kit_file(name):
    return os.path.join(KIT, name)


def manifest():
    return json.load(open(kit_file("manifest.json")))


def bounds():
    p = kit_file("bounds.json")
    return json.load(open(p)) if os.path.exists(p) else {}


def backup_db(path):
    """A consistent copy of a live SQLite database (online backup API), replaced atomically."""
    if not os.path.exists(path):
        return
    t = time.time()
    src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    tmp = path + ".backup.tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    dst = sqlite3.connect(tmp)
    src.backup(dst, pages=4096, sleep=0.01)
    dst.close(); src.close()
    os.replace(tmp, path + ".backup")
    say(f"backup of {os.path.basename(path)} written ({os.path.getsize(path + '.backup') / 1e9:.1f} GB, {time.time() - t:.0f} s)")


def _extract(t, dest):
    try:
        t.extractall(dest, filter="data")         # Python 3.12+: refuse paths that leave the destination
    except TypeError:
        t.extractall(dest)


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


# =====================================================================================================================
# pack (on the machine that has the project)
# =====================================================================================================================
def cmd_pack(a):
    root = KIT
    if not os.path.isdir(os.path.join(root, ".git")):
        raise SystemExit("pack: run this from the project's root (the directory with .git)")
    py = os.path.join(root, ".venv", "bin", "python")
    git = lambda *x, **k: subprocess.run(["git", "-C", k.get("d", root)] + list(x), check=True, capture_output=True, text=True).stdout.strip()
    # The kit ships THE WORKING TREE's sweep/ and tools/ (tracked files and new ones, not ignored ones), with a hash of
    # each file. It cannot ship a commit: a revised builder cannot be committed before its results exist, because the
    # commit hook runs the gate and the gate reports the stored results stale. import-results refuses results whose
    # engine code hash is not this tree's, so the builder, its results and the reports land in one commit afterwards.
    commit = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain", "--", *PROJECT_PATHS)
    files = sorted(f for f in git("ls-files", "-co", "--exclude-standard", "--", *PROJECT_PATHS).splitlines() if os.path.isfile(os.path.join(root, f)))
    file_sha = {f: sha256(os.path.join(root, f)) for f in files}
    tree = hashlib.sha256(json.dumps(file_sha, sort_keys=True).encode()).hexdigest()
    for name, want in ENGINE.items():
        have = git("rev-parse", "HEAD", d=os.path.join(root, "external", name))
        if have != want:
            raise SystemExit(f"pack: external/{name} is at {have}, the kit pins {want}")
    out = os.path.join(root, f"antenna-run-kit-{tree[:8]}")
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    shutil.copy(os.path.abspath(__file__), os.path.join(out, "run_kit.py"))
    with tarfile.open(os.path.join(out, "project.tar.gz"), "w:gz") as t:
        for f in files:
            t.add(os.path.join(root, f), arcname=f)
    for name, want in ENGINE.items():
        with open(os.path.join(out, name + ".tar.gz"), "wb") as fh:
            subprocess.run(["git", "-C", os.path.join(root, "external", name), "archive", "--format=tar.gz", want], check=True, stdout=fh)
    # The Python packages as wheels, so the other machine needs no network (they fit the same Python version and
    # platform as this machine's .venv; step_venv falls back to the index when they do not fit).
    wh = os.path.join(out, "wheels")
    os.makedirs(wh)
    subprocess.run([py, "-m", "pip", "download", "-q", "--only-binary=:all:", "-d", wh, "pip"] + PIP, check=True)
    for v in ("3.11", "3.12", "3.14"):               # numpy is the one wheel tied to a Python version: carry its neighbours too
        subprocess.run([py, "-m", "pip", "download", "-q", "--only-binary=:all:", "--no-deps", "--python-version", v, "-d", wh,
                        next(x for x in PIP if x.startswith("numpy"))], check=False, stderr=subprocess.DEVNULL)
    readme = os.path.join(root, "RUN-KIT-README.txt")         # what to transfer, how to install, how to run
    if os.path.exists(readme):
        with open(os.path.join(out, "README.txt"), "w") as fh:
            fh.write(open(readme).read().replace("XXXXXXXX", tree[:8]))
    for extra in ("reference_set.json", "bounds.json"):       # the RF review's data, when this commit has it
        src = os.path.join(root, "docs", "audit", "scripts", "run-kit-review", extra)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out, extra))
    old = os.path.join(root, "tools", "sweep_table.json")
    print("computing the reference results on this machine ...", flush=True)
    subprocess.run([py, os.path.abspath(__file__), "_inner", "reference", "--project", root, "--set", os.path.join(out, "reference_set.json"),
                    "--out", os.path.join(out, "reference.json"), "--workers", str(a.workers or max(1, (os.cpu_count() or 2) - 2))], check=True)
    json.dump(json.load(open(os.path.join(out, "reference.json")))["sym"], open(os.path.join(out, "sym.json"), "w"))
    info = json.loads(subprocess.run([py, os.path.join(out, "run_kit.py"), "_inner", "info", "--project", root], check=True, capture_output=True, text=True).stdout)
    kit_files = sorted(os.path.relpath(os.path.join(dp, f), out) for dp, _d, fs in os.walk(out) for f in fs if f != "manifest.json")
    man = {"commit": tree, "base_commit": commit, "differs_from_base_commit": dirty.splitlines(), "files_sha256": file_sha, "packed": time.strftime("%Y-%m-%d %H:%M:%S"), "engine": ENGINE, "pip": PIP, "info": info,
           "old_table": os.path.exists(old), "sha256": {f: sha256(os.path.join(out, f)) for f in kit_files}}
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    tar = out + ".tar.gz"
    with tarfile.open(tar, "w:gz") as t:
        t.add(out, arcname=os.path.basename(out))
    print(f"\nkit written: {tar}  ({os.path.getsize(tar) / 1e6:.1f} MB)\ntree {tree[:8]} ({len(files)} files; base commit {commit[:8]}, {len(dirty.splitlines())} files differ from it), engine code hash {info['code_hash'][:8]}, "
          f"{info['reference_rows']} reference rows.\nCopy it to the other machine, unpack, and run:  python3 run_kit.py")


# =====================================================================================================================
# steps on the computing machine
# =====================================================================================================================
def step_preflight(st, a):
    probs, pk = [], []
    if sys.version_info < MIN_PY:
        probs.append(f"Python {sys.version.split()[0]} is too old: the engine's bindings need {MIN_PY[0]}.{MIN_PY[1]} or newer")
    try:
        import ensurepip, venv  # noqa: F401
    except ImportError:
        pk.append("venv")
    if not (shutil.which("g++") or shutil.which("c++")):
        pk.append("compiler")
    if not os.path.exists(os.path.join(sysconfig.get_paths()["include"], "Python.h")):
        pk.append("headers")
    if pk:
        v = f"{sys.version_info[0]}.{sys.version_info[1]}"
        names = {"apt-get": {"venv": f"python{v}-venv", "compiler": "build-essential", "headers": f"python{v}-dev"},
                 "dnf": {"venv": "python3", "compiler": "gcc-c++", "headers": "python3-devel"},
                 "pacman": {"venv": "python", "compiler": "base-devel", "headers": "python"},
                 "zypper": {"venv": "python3", "compiler": "gcc-c++", "headers": "python3-devel"}}
        mgr = next((m for m in names if shutil.which(m)), None)
        if not mgr:
            probs.append("missing: " + ", ".join(pk) + " (a C++ compiler, Python headers, the venv module); install them with your package manager")
        else:
            cmd = ["sudo", mgr] + (["-S", "--needed", "--noconfirm"] if mgr == "pacman" else ["install", "-y"]) + sorted({names[mgr][p] for p in pk})
            say("missing system packages: " + ", ".join(pk))
            say("the command that installs them:  " + " ".join(cmd))
            if a.yes or (sys.stdin.isatty() and input("    run it now? [y/N] ").strip().lower() == "y"):
                sh(cmd)
                say("installed; re-checking")
                return step_preflight(st, a)
            probs.append("system packages missing (command above)")
    os.makedirs(WORK, exist_ok=True)
    if free_gb(WORK) < MIN_DISK_GB:
        probs.append(f"only {free_gb(WORK):.0f} GB free under {WORK}; the databases and their backups need about {MIN_DISK_GB} GB")
    try:
        ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except (ValueError, OSError):
        ram = 0
    if ram and ram < MIN_RAM_GB:
        probs.append(f"{ram:.0f} GB of memory; at least {MIN_RAM_GB} GB is needed")
    man = manifest()
    for f, h in man["sha256"].items():
        if f != "run_kit.py" and sha256(kit_file(f)) != h:
            probs.append(f"{f} does not match the kit's manifest (damaged in transit?)")
    if probs:
        fail("preflight:\n      - " + "\n      - ".join(probs))
    cpu = ""
    try:
        cpu = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except (OSError, StopIteration):
        pass
    st["machine"] = {"cpu": cpu, "threads": os.cpu_count(), "ram_gb": round(ram), "python": sys.version.split()[0], "free_gb": round(free_gb(WORK))}
    say(f"preflight ok: {cpu or 'CPU unknown'}, {os.cpu_count()} threads, {ram:.0f} GB, Python {sys.version.split()[0]}, {free_gb(WORK):.0f} GB free; kit of tree {man['commit'][:8]}")


def step_unpack(st, a):
    if os.path.exists(PROJECT):
        shutil.rmtree(PROJECT)
    os.makedirs(PROJECT)
    with tarfile.open(kit_file("project.tar.gz")) as t:
        _extract(t, PROJECT)
    wrong = [f for f, h in manifest()["files_sha256"].items() if not os.path.exists(os.path.join(PROJECT, f)) or sha256(os.path.join(PROJECT, f)) != h]
    if wrong:
        fail(f"{len(wrong)} unpacked files do not match the kit's manifest: {wrong[:5]}")
    ext = os.path.join(WORK, "engine-src")
    if os.path.exists(ext):
        shutil.rmtree(ext)
    for name in ENGINE:
        os.makedirs(os.path.join(ext, name))
        with tarfile.open(kit_file(name + ".tar.gz")) as t:
            _extract(t, os.path.join(ext, name))
    say(f"project unpacked to {PROJECT}")


def step_venv(st, a):
    v = os.path.join(WORK, "venv")
    if os.path.exists(v):
        shutil.rmtree(v)
    sh([sys.executable, "-m", "venv", v])
    wh = kit_file("wheels")
    code = 1
    if os.path.isdir(wh):
        code, _ = sh([VENV_PY, "-m", "pip", "-q", "install", "--no-index", "--find-links", wh, "--upgrade", "pip"] + PIP, check=False, quiet=True)
        say("Python packages installed from the kit's own wheels (no network used)" if not code else
            "the kit's wheels do not fit this Python; fetching the same versions from the package index instead")
    if code:
        sh([VENV_PY, "-m", "pip", "-q", "install", "--upgrade", "pip"], quiet=True)
        sh([VENV_PY, "-m", "pip", "-q", "install"] + PIP)
    st["packages_from"] = "kit wheels" if not code else "package index"
    _, fr = sh([VENV_PY, "-m", "pip", "freeze"], quiet=True)
    st["pip_freeze"] = fr.split()
    say("virtual environment ready: " + ", ".join(x for x in fr.split() if x.split("==")[0] in ("numpy", "openpyxl", "swig")))


def step_engine(st, a):
    d = os.path.join(WORK, "engine-src", "python-necpp", "PyNEC")
    link = os.path.join(d, "necpp_src")
    if os.path.lexists(link):
        os.remove(link) if os.path.islink(link) or os.path.isfile(link) else shutil.rmtree(link)
    os.symlink(os.path.join("..", "..", "necpp"), link)
    sh([os.path.join(WORK, "venv", "bin", "swig"), "-c++", "-python", "-Inecpp_src/src", "-I.", "PyNEC.i"], cwd=d)
    sh([VENV_PY, "-m", "pip", "-q", "install", "--no-build-isolation", "--force-reinstall", "--no-deps", "."], cwd=d)
    r = inner("canary")
    if abs(r["canary"] - CANARY) > CANARY_TOL:
        fail(f"the engine was built but its canary reads {r['canary']:.4f} ohm, not {CANARY} (the unfixed library reads 40.7996)")
    say(f"engine built; canary {r['canary']:.4f} ohm (fixed Sommerfeld ground)")


def step_tests(st, a):
    man = manifest()
    info = inner("info")
    if info["code_hash"] != man["info"]["code_hash"]:
        fail(f"engine code hash here is {info['code_hash'][:8]}, the kit was packed from {man['info']['code_hash'][:8]}: the unpacked files are not the packed ones")
    say(f"T2 cross-machine reference: {man['info']['reference_rows']} antennas ...")
    out = os.path.join(WORK, "reference-here.json")
    inner("reference", "--set", kit_file("reference_set.json"), "--at", kit_file("reference.json"), "--out", out, "--workers", str(workers(a)), stream=True)
    here, there = json.load(open(out)), json.load(open(kit_file("reference.json")))
    q_tol = {"fR": "R", "fX": "X", "f_dx_mean": "gain", "f_dx_worst": "gain", "f_peak": "gain",                     # level A: the same geometry
             "R": "R", "X": "X", "whip_ft": "whip_ft", "coil_uH": "coil_uH", "dx_mean": "gain", "dx_worst": "gain", "agt_dB": "agt_dB"}   # level B: solved
    stop_, warn_, worst = [], [], {}
    d = abs(here["canary"] - there["canary"]); worst["canary"] = d
    (stop_ if d > REF_STOP["canary"] else warn_ if d > REF_PASS["canary"] else []).append(f"canary {here['canary']!r} here, {there['canary']!r} there")
    sh_ = {(x["f"], x["n"]): x["L"] for x in here["sym"]}
    for x in there["sym"]:
        d = abs(sh_.get((x["f"], x["n"]), 1e9) - x["L"]); worst["sym_ft"] = max(worst.get("sym_ft", 0), d)
    for key, ref in there["rows"].items():
        got = here["rows"].get(key)
        if got is None or got.get("status") != ref.get("status"):
            stop_.append(f"{key}: status {got and got.get('status')!r} here, {ref.get('status')!r} on the packing machine")
            continue
        for q, t in q_tol.items():
            if ref.get(q) is None:
                continue
            d = abs(got[q] - ref[q]); worst[q] = max(worst.get(q, 0.0), d)
            if d > REF_PASS[t]:
                (stop_ if d > REF_STOP[t] else warn_).append(f"{key}: {q} {got[q]:.9g} here, {ref[q]:.9g} there (difference {d:.2g}; pass {REF_PASS[t]:g}, stop {REF_STOP[t]:g})")
    st["reference_worst"] = worst
    st["reference_verdict"] = "different results" if stop_ else "different build, same physics" if warn_ else "identical within the pass limits"
    say("    largest differences: " + ", ".join(f"{q} {v:.2g}" for q, v in sorted(worst.items())))
    if stop_:
        fail("T2: this machine does not reproduce the reference results:\n      - " + "\n      - ".join(stop_[:20]) +
             (f"\n      ... and {len(stop_) - 20} more" if len(stop_) > 20 else "") +
             "\n      Most likely a different compiler or library build, or a damaged source. Do not run the sweeps on this build.")
    if warn_:
        say(f"T2: {len(warn_)} differences above the pass limit and below the stop limit: a different build giving the same physics.")
        for w in warn_[:10]:
            say("      - " + w)
        say("    The results will be usable but are marked as from a different build.")
        if a.ask and sys.stdin.isatty() and input("    go on? [y/N] ").strip().lower() != "y":
            raise Stop(0)
    say("T2 passed: " + st["reference_verdict"])
    say("T3 unit tests ...")
    for t in ("sweep/tests/test_efhw.py", "sweep/tests/test_sweep.py"):
        code, txt = sh([VENV_PY, "-m", "unittest", t], cwd=PROJECT, check=False, quiet=True)
        tail = [l for l in txt.strip().splitlines() if l.strip()][-1] if txt.strip() else ""
        # Only the tests NAMED in T3_NEEDS may fail here (they read the finished database or a report the kit does not
        # carry). Any other failing test stops the kit, however many of the named ones fail beside it.
        failed = {m.group(1) for m in re.finditer(r"^(?:FAIL|ERROR): (\S+)", txt, re.M)}
        if code and (not failed or failed - T3_NEEDS):
            print(txt[-3000:])
            fail(f"T3: {t} failed" + (": " + ", ".join(sorted(failed - T3_NEEDS)) if failed - T3_NEEDS else ""))
        say(f"    {t}: {tail}" + (f"  (expected here: {', '.join(sorted(failed))} need the project's reports or the finished database)" if code else ""))
    say("T3 passed")


def workers(a):
    return a.workers or max(1, (os.cpu_count() or 2) - 2)


def inner(task, *args, stream=False):
    """Run one of this file's _inner tasks under the venv's Python, with the project on its path."""
    cmd = [VENV_PY, os.path.abspath(__file__), "_inner", task, "--project", PROJECT] + list(args)
    if stream:
        code, _ = sh(cmd, check=False)
        if code == 130:
            raise KeyboardInterrupt
        if code:
            fail(f"{task} stopped (exit {code}); the reason is above and in {LOG}")
        return None
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        print(p.stdout[-2000:], p.stderr[-4000:])
        fail(f"{task} failed")
    return json.loads(p.stdout.strip().splitlines()[-1])


def step_pilot(st, a):
    db = os.path.join(PROJECT, "sweep", "results.sqlite")
    inner("vertical", "--db", db, "--workers", str(workers(a)), "--pilot", "--report", os.path.join(WORK, "pilot.json"), stream=True)
    rep = json.load(open(os.path.join(WORK, "pilot.json")))
    st["pilot"] = {k: rep[k] for k in ("models", "not_ok", "hard", "soft", "mean_s", "full_models", "projected_hours")}
    say(f"T4 pilot: {rep['models']} models, {rep['not_ok']} not solved, {rep['hard']} hard-bound breaches, {rep['soft']} soft; "
        f"{rep['mean_s']:.1f} s per model; the full vertical grid is {rep['full_models']} models, about {rep['projected_hours']:.1f} h here at {workers(a)} workers")
    for line in rep["detail"]:
        say("    " + line)
    if rep["hard"] or rep["pilot_fail"]:
        fail("T4: the pilot breached a limit; see work/pilot.json. Nothing long has been run.")
    if a.ask and sys.stdin.isatty():
        if input("    sample run passed. Start the full run now? [y/N] ").strip().lower() != "y":
            say("stopped at your request after the sample run; run again to continue"); raise Stop(0)


def step_stage(stage):
    def run(st, a):
        db = os.path.join(PROJECT, stage["db"])
        if stage["kind"] == "vertical":
            # a rehearsal runs the stratified sample only (already stored by the sample step), through the same code
            report = os.path.join(WORK, stage["id"] + ".json")
            inner("vertical", "--db", db, "--workers", str(workers(a)), "--report", report,
                  *(["--pilot"] if st.get("rehearsal") else []),
                  *(["--seg", str(stage["seg"]), "--modes", stage["modes"], "--sample", str(stage.get("sample", 0))] if stage.get("seg") else []), stream=True)
            rep = json.load(open(report))
            st[stage["id"]] = {k: rep[k] for k in ("models", "not_ok", "hard", "soft", "duplicates", "duplicate_mismatch", "missing")}
            if rep["hard"]:
                st.setdefault("bound_rows", {})[stage["id"]] = rep["hard"]
                say(f"WARNING: {stage['what']}: {rep['hard']} models outside a stop limit; stored, listed in work/{stage['id']}.json, reported at the end")
            if rep["missing"] or rep["duplicate_mismatch"]:
                fail(f"{stage['what']}: {rep['missing']} models missing, {rep['duplicate_mismatch']} duplicate mismatches")
        else:
            cmd = [VENV_PY] + [c.format(workers=workers(a)) for c in stage["cmd"]]
            say(f"{stage['what']}: {' '.join(cmd[1:])}")
            last = [time.time()]

            def each():
                if time.time() - last[0] > BACKUP_HOURS * 3600:
                    last[0] = time.time()
                    backup_db(db)
                    if free_gb(WORK) < 5:
                        raise KeyboardInterrupt("less than 5 GB of disk left")
            before = _row_counts(db, stage)
            code, _ = sh(cmd, cwd=PROJECT, check=False, each=each,
                         env=dict(os.environ, SWEEP_WORKERS=str(workers(a)), SWEEP_LIMIT=str(st.get("rehearsal") or 0)))
            if code == 130:
                raise KeyboardInterrupt
            if code:
                fail(f"{stage['id']} exited {code}; it resumes when the kit is run again")
            after = _row_counts(db, stage)
            new = {t: after[t][0] - before.get(t, (0, 0))[0] for t in after}
            bad = {t: after[t][1] for t in after if after[t][1]}
            st.setdefault("stage_rows", {})[stage["id"]] = {"new": new, "total": {t: v[0] for t, v in after.items()}, "not_ok": bad}
            say(f"{stage['id']}: rows now " + ", ".join(f"{t} {v[0]}" for t, v in sorted(after.items())) +
                "; new this start " + (", ".join(f"{t} +{n}" for t, n in sorted(new.items()) if n) or "none"))
            if not sum(v[0] for v in after.values()):
                fail(f"{stage['id']} finished but its tables are empty: " + ", ".join(sorted(after)))
            if bad:
                # A job that raised is stored as a row with its error, and the script still exits 0. None is expected
                # (the stored databases have none). A few are carried to the final report; many stop the run here.
                n_bad, n_all = sum(bad.values()), sum(v[0] for v in after.values())
                st.setdefault("error_rows", {})[stage["id"]] = bad
                say(f"WARNING {stage['id']}: {n_bad} of {n_all} rows are stored as errors ({bad}); they are re-tried when the kit is run again")
                if n_bad > 0.05 * n_all:
                    fail(f"{stage['id']}: more than 5 % of its rows are errors; see the ERROR lines above")
        backup_db(db)
    return run


def _row_counts(db, stage):
    """{table: (rows, rows stored as errors)} for the tables a cmd stage writes."""
    if not os.path.exists(db):
        return {}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    have = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    want = stage.get("tables") or [t for t in ("run", "flux", "convergence", "calibration", "score", "config") if t in have]
    out = {}
    for t in want:
        if t not in have:
            out[t] = (0, 0); continue
        cols = {c[1] for c in con.execute(f"pragma table_info({t})")}
        bad = con.execute(f"select count(*) from {t} where status in ('error')").fetchone()[0] if "status" in cols else 0
        out[t] = (con.execute(f"select count(*) from {t}").fetchone()[0], bad)
    con.close()
    return out


def step_output_tests(st, a):
    rep = inner("output", "--report", os.path.join(WORK, "output-tests.json"), *(["--pilot"] if st.get("rehearsal") else []),
                *([] if not manifest().get("old_table") else ["--old", os.path.join(PROJECT, "tools", "sweep_table.json")]))
    for line in rep["lines"]:
        say("    " + line)
    for sid, bad in (st.get("error_rows") or {}).items():
        rep["failed"].append(f"{sid}: rows stored as errors {bad}")
    for sid, bad in (st.get("bound_rows") or {}).items():
        rep["failed"].append(f"{sid}: {bad} models outside a stop limit (see work/{sid}.json)")
    st["output_tests"] = {"failed": rep["failed"]}
    if rep["failed"]:
        fail("T6: " + "; ".join(rep["failed"]) + ". The databases are kept; do not import them until this is understood.")
    say("T6 passed")


def take_lock():
    lock = os.path.join(WORK, "lock")
    if os.path.exists(lock):
        try:
            pid = int(open(lock).read().strip() or 0)
            os.kill(pid, 0)
            raise SystemExit(f"the kit is already running here (process {pid}). To watch it:  tail -f {LOG}")
        except (ValueError, ProcessLookupError):
            pass                                          # a stale lock from a stopped run
        except PermissionError:
            raise SystemExit("the kit is already running here under another user")
    with open(lock, "w") as fh:
        fh.write(str(os.getpid()))
    import atexit
    atexit.register(lambda: os.path.exists(lock) and os.remove(lock))


def _interrupt(*_):
    raise KeyboardInterrupt


def cmd_run(a):
    os.makedirs(WORK, exist_ok=True)
    take_lock()
    signal.signal(signal.SIGTERM, _interrupt)                # kill, shutdown
    signal.signal(signal.SIGHUP, _interrupt)                 # a closed terminal
    st = load_state()
    if "rehearsal" not in st:
        if st["done"] and a.rehearse:
            raise SystemExit("--rehearse: this work directory already holds a real run; rehearse in a fresh copy of the kit")
        st["rehearsal"] = a.rehearse or 0
    elif st["rehearsal"] != (a.rehearse or 0):
        raise SystemExit(f"this work directory is a rehearsal (--rehearse {st['rehearsal']}): it holds a sample, not the data.\n"
                         "For the real run, unpack the kit afresh (or delete its work/ directory) and run:  python3 run_kit.py" if st["rehearsal"] else
                         "this work directory holds a real run; rehearse in a fresh copy of the kit")
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = "1"                                  # one thread per worker: the workers are the parallelism
    if a.nice:
        os.nice(19)
        if shutil.which("ionice"):
            subprocess.run(["ionice", "-c", "3", "-p", str(os.getpid())], check=False)
    fns = {"preflight": step_preflight, "unpack": step_unpack, "venv": step_venv, "engine": step_engine, "tests": step_tests,
           "pilot": step_pilot, "output-tests": step_output_tests}
    fns.update({"run:" + s["id"]: step_stage(s) for s in STAGES})
    if a.redo:
        if a.redo not in STEPS:
            raise SystemExit(f"--redo: no step {a.redo!r}; steps: {', '.join(STEPS)}")
        for s in STEPS[STEPS.index(a.redo):]:
            st["done"].pop(s, None)
        save_state(st)
    say(f"run kit: tree {manifest()['commit'][:8]}; {sum(s in st['done'] for s in STEPS)} of {len(STEPS)} steps already done; {workers(a)} workers" +
        (f"; REHEARSAL, {st['rehearsal']} jobs per job list" if st["rehearsal"] else ""))
    for s in STEPS:
        if s in st["done"]:
            continue
        say(f"--- {s}")
        t = time.time()
        try:
            fns[s](st, a)
        except KeyboardInterrupt as e:
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            save_state(st)
            say(f"interrupted{': ' + str(e) if str(e) else ''}; everything finished so far is stored. Run the same command again to resume")
            raise SystemExit(130)
        except Stop:
            save_state(st); raise
        st["done"][s] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t)}
        save_state(st)
        if a.stop_after == s:
            say(f"stopped after {s} as asked"); return
    say("REHEARSAL COMPLETE: every step ran on a sample. This directory holds no usable data." if st["rehearsal"] else
        "ALL STEPS DONE. Next:  python3 run_kit.py pack-results")


def cmd_status(a):
    st = load_state() if os.path.exists(STATE) else {"done": {}}
    print(f"kit of tree {manifest()['commit'][:8]}")
    for s in STEPS:
        d = st["done"].get(s)
        print(f"  {'done ' if d else 'to do'}  {s:22}" + (f"{d['at']}  {d['seconds'] / 3600:6.2f} h" if d else ""))
    for k in ("machine", "reference_worst", "pilot", "vertical", "vertical_fine", "stage_rows", "error_rows", "bound_rows", "output_tests"):
        if k in st:
            print(f"  {k}: {json.dumps(st[k])}")
    for s in STAGES:
        p = os.path.join(PROJECT, s["db"])
        if os.path.exists(p) and s["kind"] == "vertical":
            try:
                c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
                print(f"  {s['db']}: {c.execute('select count(*) from config').fetchone()[0]} models stored, {os.path.getsize(p) / 1e9:.1f} GB")
            except sqlite3.Error as e:
                print(f"  {s['db']}: {e}")


def cmd_pack_results(a):
    st = load_state()
    # The output tests are a report ON the data, not part of it: a run whose every model is stored is complete whether
    # or not they passed, and what they flagged travels with it. Anything else still to do is packed too, and named.
    left = [s for s in STEPS if s not in st["done"] and s != "output-tests"]
    man = manifest()
    out = os.path.join(KIT, f"results-{man['commit'][:8]}.tar")
    dbs = sorted({s["db"] for s in STAGES})
    sums = {}
    for d in dbs:
        p = os.path.join(PROJECT, d)
        if os.path.exists(p):
            c = sqlite3.connect(p); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); c.close()
            chk = sqlite3.connect(f"file:{p}?mode=ro", uri=True).execute("PRAGMA quick_check").fetchone()[0]
            if chk != "ok":
                raise SystemExit(f"{d}: SQLite integrity check says {chk!r}; use its .backup file")
            sums[d] = sha256(p)
    info = inner("info")
    # Provenance: the code hash covers five Python files only. This records everything else the numbers depend on.
    gxx = subprocess.run([shutil.which("g++") or "c++", "--version"], capture_output=True, text=True).stdout.splitlines()[:1]
    so = [os.path.join(dp, f) for dp, _d, fs in os.walk(os.path.join(WORK, "venv")) for f in fs if f.startswith("_PyNEC") and f.endswith(".so")]
    prov = {"compiler": gxx, "engine_sources": ENGINE, "engine_archives_sha256": {n: sha256(kit_file(n + ".tar.gz")) for n in ENGINE},
            "pynec_binary_sha256": {os.path.basename(x): sha256(x) for x in so}, "pip_freeze": st.get("pip_freeze"), "machine": st.get("machine"),
            "options_workbook_sha256": sha256(os.path.join(PROJECT, "sweep", "options.xlsx")), "kit_sha256": sha256(os.path.abspath(__file__)),
            "reference_verdict": st.get("reference_verdict"), "reference_worst": st.get("reference_worst")}
    if st.get("rehearsal"):
        left = left + [f"REHEARSAL ({st['rehearsal']} jobs per job list): a sample, not the data"]
    json.dump({"commit": man["commit"], "code_hash": info["code_hash"], "complete": not left, "left": left,
               "flagged": (st.get("output_tests") or {}).get("failed", ["the output tests have not run"]), "sha256": sums, "provenance": prov, "state": st},
              open(os.path.join(WORK, "results-manifest.json"), "w"), indent=1)
    with tarfile.open(out, "w") as t:
        for d in sums:
            t.add(os.path.join(PROJECT, d), arcname=d)
        for f in ("results-manifest.json", "run.log", "state.json", "pilot.json", "vertical.json", "vertical_fine.json", "output-tests.json", "reference-here.json"):
            if os.path.exists(os.path.join(WORK, f)):
                t.add(os.path.join(WORK, f), arcname="kit/" + f)
    print(f"{out}  ({os.path.getsize(out) / 1e9:.1f} GB){'' if not left else '  INCOMPLETE, still to run: ' + ', '.join(left)}\nCarry it back and run:  python3 run_kit.py import-results {os.path.basename(out)}")


def cmd_import_results(a):
    root = KIT
    if not os.path.isdir(os.path.join(root, ".git")):
        raise SystemExit("import-results: run this from the project's root")
    with tarfile.open(a.tar) as t:
        man = json.load(t.extractfile("kit/results-manifest.json"))
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        info = json.loads(subprocess.run([os.path.join(root, ".venv", "bin", "python"), os.path.abspath(__file__), "_inner", "info", "--project", root],
                                         check=True, capture_output=True, text=True).stdout)
        left = [x for x in man["left"] if x != "output-tests"]          # see cmd_pack_results: T6 is a report, not data
        if left:
            raise SystemExit("these results are not finished; still to run: " + ", ".join(left))
        flagged = man.get("flagged") or (man["state"].get("output_tests") or {}).get("failed") or []
        flagged = flagged + [f"{k}: {v} models outside a stop limit" for k, v in (man["state"].get("bound_rows") or {}).items()
                             if not any(k + ":" in f for f in flagged)]
        if man["code_hash"] != info["code_hash"]:
            raise SystemExit(f"the results were made by engine code {man['code_hash'][:8]}; this tree is {info['code_hash'][:8]} (commit {head[:8]}; the kit was {man['commit'][:8]}).\n"
                             "Check out the commit the kit was packed from, then import.")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for d, h in man["sha256"].items():
            dst = os.path.join(root, d)
            if os.path.exists(dst):
                os.replace(dst, dst + ".before-" + stamp)
                for ext in ("-wal", "-shm"):
                    if os.path.exists(dst + ext):
                        os.replace(dst + ext, dst + ".before-" + stamp + ext)
            t.extract(d, root)
            if sha256(dst) != h:
                raise SystemExit(f"{d}: checksum differs from the one recorded on the computing machine")
            print(f"imported {d}; the previous file is kept as {os.path.basename(dst)}.before-{stamp}")
        os.makedirs(os.path.join(root, "sweep", "logs"), exist_ok=True)
        for m in t.getmembers():
            if m.name.startswith("kit/"):
                m.name = f"run-kit-{man['commit'][:8]}-" + os.path.basename(m.name)
                t.extract(m, os.path.join(root, "sweep", "logs"))
    if flagged:
        print("the output tests on the computing machine flagged, for a person to read (sweep/logs/run-kit-*-run.log):")
        for f in flagged:
            print("    " + f)
    print("done. Next on this machine: regenerate the reports and run tools/check_all.sh.")


# =====================================================================================================================
# _inner: runs under the venv's Python with the project importable
# =====================================================================================================================
def _proj(project):
    sys.path.insert(0, os.path.join(project, "sweep")); sys.path.insert(0, os.path.join(project, "tools"))


def _klass(cfg):
    if cfg["loaded"]:
        return "loaded-base" if cfg.get("loading") == "base" else "loaded-mo3"
    return {"1/4": "qw"}.get(cfg.get("whip_mode"), cfg.get("whip_mode"))


def _measure(cfg, res, M, np):
    """The numbers the tests look at, from one compute.run_config result."""
    import math
    out = {"status": res["status"], "solver": res.get("solver_status"), "klass": _klass(cfg), "band": cfg["band"], "n": cfg["n"]}
    op = next((o for o in res["ops"] if o["kind"] == "X0"), None)
    if res["status"] != "ok" or op is None:
        return out
    G = np.asarray(op["G"], dtype=float)
    agt_db = 10 * math.log10(op["agt"])
    worst, mean, _aimed, _ = M.window(G, 5.0, 20.0)
    out.update(R=op["R"] * op["agt"], X=op["X"], whip_ft=op["whip_ft"], agt_dB=agt_db,
               dx_mean=float(mean - agt_db), dx_worst=float(worst - agt_db), peak=float(G.max() - agt_db),
               horizon=float(G[0].max()), zenith_spread=float(G[-1].max() - G[-1].min()),
               sky=op["sky"] / op["agt"] if op.get("sky") else None, lumped=op.get("lumped_frac"),
               coil_uH=op.get("coil_uH"), choke_frac=op.get("choke_frac"), energy_ok=int(op.get("energy_ok", 1)),
               kq=op["whip_ft"] * cfg["f_mhz"] / 245.893, kh=(op["whip_ft"] + cfg["radial_ft"]) * cfg["f_mhz"] / 491.786,
               sym100=str(cfg.get("radial_length", "")).startswith("1.00"))
    return out


def _row_checks(m, lim):
    """[(id, what, stop?, value)] for every reviewed bound this result breaks."""
    out, k = [], m["klass"]

    def chk(bid, what, v, stop=True, hi_stop_lo_warn=False):
        if v is None:
            return
        lo, hi = lim[bid]
        if isinstance(hi, dict):
            hi = hi.get(m["band"])
        if v != v or abs(v) == float("inf"):
            out.append(("B01", what + " is not a number", True, v)); return
        if hi is not None and v > hi:
            out.append((bid, what, stop, v))
        elif lo is not None and v < lo:
            out.append((bid, what, stop and not hi_stop_lo_warn, v))

    chk("B02", "gain at the horizon over real ground, dBi", m["horizon"])
    chk("B03", "spread of gain over azimuth at the zenith, dB", m["zenith_spread"])
    chk("B06", "peak corrected gain, dBi", m["peak"])
    chk({"qw": "B07", "5/8": "B08", "3/4": "B08"}.get(k, "B09"), "DX-window mean gain, dBi", m["dx_mean"], hi_stop_lo_warn=True)
    chk("B10", "DX weakest azimuth minus DX mean, dB", m["dx_worst"] - m["dx_mean"] - 1e-9)
    chk("B12", "AGT correction, dB", m["agt_dB"])
    chk("B13", "AGT correction, dB (warning band)", m["agt_dB"], stop=False)
    chk("B17", "share of input power radiated to the sky", m["sky"])
    if m["sky"] is not None and m["lumped"] is not None:
        chk("B18", "sky share plus lumped losses", m["sky"] + m["lumped"])
        chk("B19", "sky share plus lumped losses (warning)", m["sky"] + m["lumped"], stop=False)
    if m["energy_ok"] == 0:
        out.append(("B16", "energy check: lumped losses exceed the input power", True, 0))
    if m["solver"] == "ok" and k in ("qw", "3/4", "loaded-mo3"):    # only where the solver was asked for X = 0 and says it got there
        chk("B20" if k == "loaded-mo3" else "B21", "|X| at resonance, ohm", abs(m["X"]))
    chk("B26", "whip length, ft", m["whip_ft"])
    if k == "qw":
        chk("B23", "resonant whip against a free-space quarter wave", m["kq"])
        if m["sym100"]:
            chk("B24", "resonant whip against a free-space quarter wave, 1.00 x sym radials", m["kq"])
        chk("B25", "whip plus radial against a free-space half wave", m["kh"])
        chk("B27" if m["n"] == 1 else "B28", "feed resistance at resonance, ohm", m["R"])
        chk("B39", "share of input power in the choke", m["choke_frac"], stop=False)
    if k == "loaded-mo3":
        chk("B31", "feed resistance at resonance, ohm", m["R"])
        chk("B32", "coil inductance, uH", m["coil_uH"])
    if k.startswith("loaded"):
        chk("B40", "share of input power in the choke", m["choke_frac"], stop=False)
    return out


def _limits():
    lim = dict(LIMITS)
    for b_ in bounds().get("bounds", []):
        if b_["id"] in lim and (b_["lo"] is None or isinstance(b_["lo"], (int, float))) and (b_["hi"] is None or isinstance(b_["hi"], (int, float, dict))):
            lim[b_["id"]] = (b_["lo"], b_["hi"])
    return lim


def _fixed(cfg, whip_ft, coil_uH, seg):
    """Level A of the reference test: one solve at a GIVEN geometry (no root finding), raw numbers."""
    import math
    from dataclasses import replace
    import numpy as np, models as M, compute
    a = compute.antenna_of(cfg, seg)
    a = replace(a, whip_ft=whip_ft, **({"coil_uH": coil_uH} if a.loaded and coil_uH else {}))
    r = M.solve(a, pattern=True, currents=a.loaded)
    G = np.asarray(r["G"], dtype=float)
    worst, mean, _aimed, _ = M.window(G, 5.0, 20.0)
    return {"fR": r["Z"].real, "fX": r["Z"].imag, "f_dx_mean": float(mean), "f_dx_worst": float(worst), "f_peak": float(G.max())}


def _ref_job(args):
    key, cfg, seg = args
    import numpy as np, models as M, compute
    try:
        m = _measure(cfg, compute.run_config(cfg, seg_ft=seg), M, np)
        if m["status"] == "ok":
            at = cfg.get("_at") or {"whip_ft": m["whip_ft"], "coil_uH": m["coil_uH"]}       # the packing machine's geometry, if given
            m.update(_fixed(cfg, at["whip_ft"], at["coil_uH"], seg))
        return key, m
    except Exception as e:                                         # recorded, never silent
        return key, {"status": f"error: {type(e).__name__}: {e}"}


AXES = ("band", "mode", "loaded", "whip_mode", "n", "layout", "feed_ft", "tip_ft", "radial_length", "soil_name", "eps_r", "coil_Q", "loading")


def _expand(workers_n, con, pool, seg=None, modes=None, sample=0):
    """Every job of the vertical grid, exactly as sweep/runner.py builds them (same keys). With seg and modes: the rows
    of those whip modes only, at that segment length (their keys carry it). The radials keep the grid's own lengths."""
    import options as O, store as S, runner as R, models as M
    opts = O.read()
    offsets = [float(v) for v in O.values(opts, "whip_offset_pct", "20 m", False)]
    chash = S.code_hash()
    canary = R.pin_or_die()
    sym = R.sym_lengths(con, pool, opts, [], [], R.SEG_FT, chash)
    configs, skipped = O.expand(opts, sym, None, None, None)
    wt, tol, jobs, seen = R.whip_table(), M.TOL, [], set()
    sg = seg or R.SEG_FT
    if modes:                                    # those whip modes in full, and a fixed spread of the others
        rest = [c for c in configs if c.get("whip_mode") not in modes]
        spread = {id(j[1]) for j in _stratified([(None, c, None) for c in rest], per=sample)} if sample else set()
        configs = [c for c in configs if c.get("whip_mode") in modes or id(c) in spread]
    for cfg in configs:
        cfg["offsets_pct"] = offsets
        cfg["agt_tol_db"] = float(opts["scoring"].get("agt_tolerance_dB", 1.0))
        key = S.cache_key(cfg, sg, canary, chash, wt, tol)
        if key not in seen:
            seen.add(key); jobs.append((key, cfg, sg))
    return jobs, skipped, chash, canary


def _stratified(jobs, per=2):
    """A small sample in which every value of every axis appears at least `per` times on every band."""
    import random
    rnd = random.Random(20261114)
    order = list(range(len(jobs))); rnd.shuffle(order)
    need, pick = {}, []
    for i in order:
        cfg = jobs[i][1]
        cover = [(cfg["band"], ax, json.dumps(cfg.get(ax))) for ax in AXES if ax != "band"]
        if any(need.get(c, 0) < per for c in cover):
            pick.append(i)
            for c in cover:
                need[c] = need.get(c, 0) + 1
    return [jobs[i] for i in sorted(pick)]


def _kit_worker_init():
    signal.signal(signal.SIGINT, signal.SIG_IGN)             # the parent decides when to stop; a worker never dies mid-model
    signal.signal(signal.SIGTERM, signal.SIG_DFL)            # ... and when it does, the worker goes at once (the parent's handler is inherited)
    import runner as R
    R._worker_init()


def _seed_sym(con, chash):
    """Use the packing machine's symmetric radial lengths, so both machines model the very same wires (they are solved
    numerically and enter every configuration's key at full precision)."""
    p = kit_file("sym.json")
    if not os.path.exists(p):
        return 0
    rows = json.load(open(p))
    for r in rows:
        k = f"{r['f']}|{r['n']}|{r['eps']}|{r['seg']}|{chash}"
        con.execute("INSERT OR REPLACE INTO sym VALUES (?,?,?,?,?,?,?,?,?)", (k, "", "", r["f"], r["n"], r["eps"], r["seg"], r["L"], chash))
    con.commit()
    return len(rows)


def inner_vertical(a):
    """The vertical grid with monitors. Pilot: a stratified sample, results kept (they count toward the full run)."""
    _proj(a.project)
    import multiprocessing as mp
    import numpy as np, models as M, store as S, runner as R
    lim = _limits()
    con = S.connect(a.db)
    stop = {"now": False}
    signal.signal(signal.SIGINT, lambda *_: stop.update(now=True))
    signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))
    with mp.Pool(a.workers, initializer=_kit_worker_init) as pool:
        seeded = _seed_sym(con, S.code_hash())
        jobs, skipped, chash, canary = _expand(a.workers, con, pool, a.seg, a.modes.split(",") if a.modes else None, a.sample or 0)
        if not a.seg and not con.execute("SELECT 1 FROM skipped WHERE run_id='kit-grid' LIMIT 1").fetchone():
            # the combinations the grid refuses, with the reason, as sweep/runner.py records them (the reports list them)
            con.executemany("INSERT INTO skipped(run_id, band, mode, combo_json, reason) VALUES (?,?,?,?,?)",
                            [("kit-grid", s["band"], s["mode"], json.dumps(s), s["reason"]) for s in skipped])
        con.execute("INSERT OR REPLACE INTO meta VALUES ('code_hash', ?)", (chash,))
        con.execute("INSERT OR REPLACE INTO meta VALUES ('canary_R', ?)", (f"{canary:.4f}",))
        con.commit()
        full = len(jobs)
        if a.pilot:
            jobs = _stratified(jobs)
        done = S.done_keys(con)
        todo = [j for j in jobs if j[0] not in done]
        print(f"{'pilot' if a.pilot else 'vertical grid'}: {len(jobs)} models ({full} in the full grid), {len(jobs) - len(todo)} already stored, {len(todo)} to run, "
              f"{a.workers} workers, engine {chash[:8]}, canary {canary:.4f}, {seeded} symmetric lengths from the packing machine", flush=True)
        stats = {"models": 0, "not_ok": 0, "hard": 0, "soft": 0, "duplicates": 0, "duplicate_mismatch": 0, "secs": 0.0}
        detail, by_bound, win_bad = [], {}, []
        agt_big, cells = {}, {}                              # B14, B42 (judged on the pilot)
        t0 = last_bk = last_say = last_commit = last_result = time.time()
        parent, reason = os.getppid(), None
        pending, nxt = {}, 0                                 # AsyncResult -> (job, first measurement or None)

        def tag(cfg):
            return json.dumps({k: cfg.get(k) for k in AXES})

        def handle(job, res, first):
            key, cfg, _seg = job
            m = _measure(cfg, res, M, np)
            if first is not None:                            # the second run of a duplicate
                stats["duplicates"] += 1
                if any(first.get(q) != m.get(q) for q in ("status", "R", "X", "whip_ft", "dx_mean", "dx_worst", "agt_dB", "peak")):
                    stats["duplicate_mismatch"] += 1
                    detail.append(f"DUPLICATE MISMATCH {tag(cfg)}: first {first}, second {m}")
                return
            S.write_result(con, key, cfg, _seg, chash, canary, res)
            stats["models"] += 1; stats["secs"] += res.get("runtime_s", 0.0)
            ok = res["status"] == "ok"
            cell = cells.setdefault((cfg["band"], cfg["n"], str(cfg.get("radial_length"))), [0, 0]); cell[0] += 1
            if not ok:
                stats["not_ok"] += 1; cell[1] += 1
                con.execute("INSERT INTO skipped(run_id, band, mode, combo_json, reason) VALUES (?,?,?,?,?)",
                            ("kit", cfg["band"], cfg["mode"], json.dumps(cfg), f"solver: {res['status']} ({res.get('solver_status')})"))
                if str(res["status"]).startswith("error"):
                    stats["hard"] += 1; by_bound["B01 a model raised an error"] = by_bound.get("B01 a model raised an error", 0) + 1
                    detail.append(f"STOP B01 {res['status']}: {tag(cfg)}")
            win_bad.append(0 if ok else 1)
            if ok:
                g = agt_big.setdefault(m["klass"], [0, 0]); g[0] += 1; g[1] += abs(m["agt_dB"]) > 0.5
                for bid, what, hard, v in _row_checks(m, lim):
                    if hard and a.seg:      # the limits were set on the 0.5 ft grid; at finer segments a breach is a
                        hard = False        # finding about segment size, recorded and reported, never a stop
                        detail.append(f"FINDING at {a.seg:g} ft segments, outside the 0.5 ft grid's limit: {bid} {what} = {v:.6g}: {tag(cfg)}")
                        by_bound["over a 0.5 ft-grid stop limit at finer segments"] = by_bound.get("over a 0.5 ft-grid stop limit at finer segments", 0) + 1
                    stats["hard" if hard else "soft"] += 1
                    by_bound[f"{bid} {what}"] = by_bound.get(f"{bid} {what}", 0) + 1
                    if hard or len(detail) < 40:
                        detail.append(f"{'STOP' if hard else 'warn'} {bid} {what} = {v:.6g}: {tag(cfg)}")
                if not a.pilot and stats["models"] % DUP_EVERY == 0:
                    pending[pool.apply_async(R._cfg_job, (job,))] = (job, m)

        while True:
            while nxt < len(todo) and len(pending) < 3 * a.workers:     # a short queue: a stop takes effect at once
                pending[pool.apply_async(R._cfg_job, (todo[nxt],))] = (todo[nxt], None); nxt += 1
            ready = [r_ for r_ in pending if r_.ready()]
            if not ready:
                time.sleep(0.2)
            for r_ in ready:
                job, first = pending.pop(r_)
                _key, _cfg, res = r_.get()
                last_result = time.time()
                handle(job, res, first)
            now = time.time()
            if now - last_commit > 20:
                con.commit(); last_commit = now
            if now - last_say > 60:
                last_say = now
                rate = stats["models"] / (now - t0)
                print(f"  {stats['models']}/{len(todo)}  {(len(todo) - stats['models']) / max(rate, 1e-9) / 3600:.2f} h to go  "
                      f"not solved {stats['not_ok']}, warnings {stats['soft']}, stops {stats['hard']}, duplicates {stats['duplicates']} (mismatch {stats['duplicate_mismatch']})", flush=True)
            if now - last_bk > BACKUP_HOURS * 3600:
                last_bk = now; con.commit(); backup_db(a.db)
            if free_gb(os.path.dirname(a.db)) < 5:
                reason = "less than 5 GB of disk left"
            if stats["hard"] > max(HARD_FEW, HARD_SHARE * stats["models"]) and not a.pilot:   # the pilot runs to the end
                reason = f"{stats['hard']} models breached a stop limit: too many to be outliers"
            if stats["duplicate_mismatch"]:
                reason = "a model run twice gave two answers (suspect memory, heat or a damaged build)"
            if len(win_bad) >= WINDOW:
                if sum(win_bad[-WINDOW:]) / WINDOW > MAX_NOT_OK and not a.pilot:
                    reason = f"more than {MAX_NOT_OK:.0%} of the last {WINDOW} models did not solve"
                del win_bad[:-WINDOW]
            if now - last_result > STALL_MIN * 60 and pending:
                reason = f"no model finished in {STALL_MIN} minutes (a worker killed for memory, or a hung solve)"
            if os.getppid() != parent:
                stop["now"] = True                           # the kit that started this is gone
            if reason or stop["now"] or (nxt >= len(todo) and not pending):
                break
        con.commit()
        if reason or stop["now"]:
            print(("PAUSED: " + reason) if reason else "interrupted", flush=True)
            pool.terminate()
    missing = 0 if a.pilot else len([j for j in jobs if j[0] not in S.done_keys(con)])
    lines = [f"{n}: {c}" for n, c in sorted(by_bound.items())]
    pilot_fail = []
    if a.pilot:
        for k, (n, big) in sorted(agt_big.items()):
            cap = lim["B14"][1].get(k)
            share = 100.0 * big / max(n, 1)
            lines.append(f"B14 share of {k} models with |AGT| above 0.5 dB: {share:.0f} % of {n} (limit {cap} %)")
            if cap is not None and n >= 20 and share > cap and not a.seg:
                pilot_fail.append(f"B14 {k}: {share:.0f} % above 0.5 dB AGT, limit {cap} %")
        for (band, n, rl), (tot, bad) in sorted(cells.items()):
            if tot >= 10 and 100.0 * bad / tot > lim["B42"][1]:
                pilot_fail.append(f"B42 {band}, {n} radial(s), {rl}: {bad} of {tot} refused")
        lines += ["GO / NO-GO " + x for x in pilot_fail]
    rep = dict(stats, missing=missing, full_models=full, by_bound=by_bound, pilot_fail=pilot_fail,
               mean_s=stats["secs"] / max(stats["models"], 1), not_ok_share=stats["not_ok"] / max(stats["models"], 1))
    rep["projected_hours"] = rep["mean_s"] * full / a.workers / 3600
    rep["detail"] = lines + detail[:80]
    json.dump(rep, open(a.report, "w"), indent=1)
    con.close()
    if stop["now"] and not reason:
        print("everything finished so far is stored", flush=True); sys.exit(130)
    if reason:
        print(f"Everything finished so far is stored; the evidence is in {a.report}", flush=True); sys.exit(2)


def _ref_filter(w):
    """A reviewed reference row (docs/audit/scripts/run-kit-review/reference_set.json) as a filter on the grid, or None if
    this commit's grid cannot express it (a soil, choke, segment size or radiator the present builder does not have)."""
    rad = {"qw": (False, "1/4", None), "5/8": (False, "5/8", None), "3/4": (False, "3/4", None),
           "loaded-mo3": (True, "1/4", "mo3"), "loaded-base": (True, "1/4", "base")}.get(w.get("radiator"))
    if rad is None or w.get("soil") not in ("poor", "avg", "good") or w.get("choke") != "13 t" or w.get("seg_ft", 0.5) != 0.5:
        return None
    f = {"band": w["band"], "f_mhz": w["f_mhz"], "loaded": rad[0], "whip_mode": rad[1], "n": w["n_radials"], "layout": w["layout"],
         "feed_ft": float(w["feed_ft"]), "tip_ft": None if w["tip_ft"] in ("flat", None) else float(w["tip_ft"]), "soil_name": w["soil"]}
    if rad[2]:
        f["loading"] = rad[2]
    if w.get("coil_Q") is not None:
        f["coil_Q"] = float(w["coil_Q"])
    return f, str(w.get("radial") or "")


def inner_reference(a):
    """Compute the reference antennas. With --at FILE, level A is evaluated at that file's solved geometry."""
    _proj(a.project)
    import multiprocessing as mp
    import options as O, runner as R, store as S
    canary = R.pin_or_die()
    want = json.load(open(a.set))["rows"] if a.set and os.path.exists(a.set) else []
    at = json.load(open(a.at))["rows"] if a.at else {}
    con = S.connect(":memory:")
    chash = S.code_hash()
    with mp.Pool(a.workers, initializer=_kit_worker_init) as pool:
        _seed_sym(con, chash)
        opts = O.read()
        sym = R.sym_lengths(con, pool, opts, [], [], R.SEG_FT, chash)
        configs, _ = O.expand(opts, sym, None, None, None)
        offsets = [float(v) for v in O.values(opts, "whip_offset_pct", "20 m", False)]
        pick, unmatched = {}, []
        for w in want:
            flt = _ref_filter(w)
            m = [] if flt is None else [c for c in configs if all(c.get(k) == v for k, v in flt[0].items()) and str(c.get("radial_length", "")).startswith(flt[1])
                                        and c.get("eps_r") == O.BASE_EPS_R]
            if m:
                pick[w["id"]] = m[0]
            else:
                unmatched.append(w["id"])
        for i, (_k, c, _s) in enumerate(_stratified([(None, c, None) for c in configs], per=1)[:40]):   # and a spread of the grid itself
            pick[f"S{i + 1:02d}"] = c
        jobs = []
        for key, c in pick.items():
            c = dict(c, offsets_pct=offsets)
            if at.get(key, {}).get("status") == "ok":
                c["_at"] = {"whip_ft": at[key]["whip_ft"], "coil_uH": at[key]["coil_uH"]}
            jobs.append((key, c, R.SEG_FT))
        rows = dict(pool.imap_unordered(_ref_job, jobs, chunksize=1))
    syms = [{"f": f, "n": n, "eps": e, "seg": sg, "L": L} for f, n, e, sg, L in con.execute("select f_mhz, n, eps_r, seg_ft, length_ft from sym")]
    json.dump({"canary": canary, "code_hash": chash, "rows": rows, "sym": syms, "not_expressible_in_this_commit": unmatched},
              open(a.out, "w"), indent=0, sort_keys=True)
    print(f"{len(rows)} reference antennas computed ({len(pick) - 40 if len(pick) > 40 else 0} from the reviewed set; "
          f"{len(unmatched)} reviewed rows need the revised builder or the EFHW hook: {' '.join(unmatched)})", flush=True)


def inner_info(a):
    _proj(a.project)
    import store as S
    n = 0
    p = kit_file("reference.json")
    if os.path.exists(p):
        n = len(json.load(open(p))["rows"])
    print(json.dumps({"code_hash": S.code_hash(), "reference_rows": n, "python": sys.version.split()[0]}))


def inner_canary(a):
    _proj(a.project)
    import pynec_pin
    print(json.dumps({"canary": pynec_pin.canary_resistance()}))


def inner_output(a):
    """T6: completeness is checked by each stage; here the table, its interpolation test and old against new."""
    _proj(a.project)
    lines, failed = [], []
    py = sys.executable
    old = json.load(open(a.old)) if a.old and os.path.exists(a.old) else None       # read BEFORE it is rewritten
    for name, cmd, must in (("extract (tools/sweep_table.py)", [py, "tools/sweep_table.py"], True),
                            ("interpolation at the mandate's tolerances", [py, "tools/check_sweep_table.py", "--strict"], True),
                            ("unit tests against the finished database", [py, "-m", "unittest", "sweep/tests/test_sweep.py"], True)):
        if not os.path.exists(os.path.join(a.project, cmd[1])) and cmd[1] != "-m":
            lines.append(f"{name}: not in this commit, skipped"); continue
        p = subprocess.run(cmd, cwd=a.project, capture_output=True, text=True)
        tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
        bad = p.returncode != 0
        if bad and cmd[1] == "-m":                                 # the two tests that read the project's reports cannot pass here
            names = {m.group(1) for m in re.finditer(r"^(?:FAIL|ERROR): (\S+)", p.stdout + p.stderr, re.M)}
            bad = not names or bool(names - T3_NEEDS)
            tail = [tail[0] + (f"; outside the expected two: {', '.join(sorted(names - T3_NEEDS))}" if bad else "; only the two report-reading tests, expected here")]
        lines.append(f"{name}: {'FAILED' if bad else 'ok'}  {tail[0][:200]}")
        if bad and a.pilot and "Traceback" not in p.stdout + p.stderr:
            lines[-1] += "   (rehearsal: a sample of the data cannot pass this; it ran to its end, which is what is tested)"
        elif bad and must:
            failed.append(name)
    new_p = os.path.join(a.project, "tools", "sweep_table.json")
    if old and os.path.exists(new_p):
        new = json.load(open(new_p))
        ax = ("band", "f_mhz", "soil", "n", "layout", "feed_ft", "tip_ft", "radial_factor", "eps_r")
        idx = lambda t: {tuple(t["columns"][k][i] for k in ax): i for i in range(t["meta"]["rows"])}
        io, inw = idx(old), idx(new)
        band_lim = bounds().get("old_vs_new", {"dx_mean": [-0.40, 0.10], "R": [-1.0, 3.0], "whip_pct": [-2.5, 0.5]})
        shared = [k for k in io if k in inw]
        d = {"dx_mean": [], "R": [], "whip_pct": []}
        for k in shared:
            i, j = io[k], inw[k]
            d["dx_mean"].append(new["columns"]["dx_mean"][j] - old["columns"]["dx_mean"][i])
            d["R"].append(new["columns"]["R"][j] - old["columns"]["R"][i])
            d["whip_pct"].append(100 * (new["columns"]["whip_ft"][j] / old["columns"]["whip_ft"][i] - 1))
        lines.append(f"old against new on {len(shared)} shared unloaded nodes (new minus old):")
        for q, v in d.items():
            if not v:
                continue
            v.sort(); lo, hi = band_lim[q]
            out = sum(1 for x in v if not lo <= x <= hi)
            lines.append(f"    {q}: min {v[0]:+.3f}, median {v[len(v) // 2]:+.3f}, max {v[-1]:+.3f}; expected {lo:+.2f} to {hi:+.2f}; {out} outside")
            if out > 0.01 * len(v):                          # reported, not a failure: the bands are estimates made before
                lines.append(f"    NOTE {q}: {out} of {len(v)} outside the expected band; look at these when the data is back")
    rep = {"lines": lines, "failed": failed}
    json.dump(rep, open(a.report, "w"), indent=1)
    print(json.dumps(rep))


# =====================================================================================================================
def main():
    if len(sys.argv) > 1 and sys.argv[1] == "_inner":
        ap = argparse.ArgumentParser()
        ap.add_argument("task"); ap.add_argument("--project"); ap.add_argument("--db"); ap.add_argument("--workers", type=int, default=4)
        ap.add_argument("--seg", type=float); ap.add_argument("--modes"); ap.add_argument("--sample", type=int, default=0)
        ap.add_argument("--pilot", action="store_true"); ap.add_argument("--report"); ap.add_argument("--set"); ap.add_argument("--out"); ap.add_argument("--old"); ap.add_argument("--at")
        a = ap.parse_args(sys.argv[2:])
        return {"vertical": inner_vertical, "reference": inner_reference, "info": inner_info, "canary": inner_canary, "output": inner_output}[a.task](a)
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", nargs="?", default="run", choices=["run", "status", "pack", "pack-results", "import-results"])
    ap.add_argument("tar", nargs="?")
    ap.add_argument("--workers", "--cores", dest="workers", type=int, default=0,
                    help="CPU cores to use: one model per core, every stage. Default: all but two. To change it during a run, "
                         "press Ctrl-C and start again with another number; nothing finished is repeated")
    ap.add_argument("--unattended", action="store_true", help="accepted for old command lines; the kit no longer asks unless --ask")
    ap.add_argument("--ask", action="store_true"); ap.add_argument("--yes", action="store_true"); ap.add_argument("--nice", action="store_true")
    ap.add_argument("--rehearse", type=int, default=0)
    ap.add_argument("--redo"); ap.add_argument("--stop-after"); ap.add_argument("--partial", action="store_true")
    a = ap.parse_args()
    {"run": cmd_run, "status": cmd_status, "pack": cmd_pack, "pack-results": cmd_pack_results, "import-results": cmd_import_results}[a.command](a)


if __name__ == "__main__":
    main()
