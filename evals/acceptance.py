"""One-command acceptance checklist for the running Mac mini.

    uv run python evals/acceptance.py            # quick checks, about 30 s, no model calls
    uv run python evals/acceptance.py --full     # also the privacy gate (38 utterances with the real model)

Each line prints PASS, FAIL or SKIP and what was checked. Exit code 1 if anything failed. Read-only: it sends no
message, changes no setting and asks the child's service only for its start page.

Checks that need a person (not automated here): reaching Kit from a phone outside the tailnet, a real Telegram message
arriving, recovery after a reboot, recognition on the child's own recordings.
"""

import argparse
import re
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAILSCALE = "/Applications/Tailscale.app/Contents/MacOS/Tailscale"
PORTS = {8730: "pet (iPad)", 8731: "watch API", 8732: "parent review page", 11434: "Ollama"}
LAUNCHD = "com.curiositypet.server"
results: list[tuple[str, str, str]] = []


def check(name):
    def wrap(fn):
        def run(*a, **k):
            try:
                status, detail = fn(*a, **k)
            except Exception as e:  # noqa: BLE001  one broken check must not hide the others
                status, detail = "FAIL", f"{type(e).__name__}: {e}"
            results.append((status, name, detail))
            print(f"{status:4}  {name}: {detail}", flush=True)
        return run
    return wrap


def sh(*cmd, timeout=60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT)


def http_code(url: str, host: str | None = None, origin: str | None = None, method: str = "GET") -> str:
    cmd = ["curl", "-s", "-o", "/dev/null", "-m", "4", "-w", "%{http_code}", "-X", method, url]
    if host:
        cmd += ["-H", f"Host: {host}"]
    if origin:
        cmd += ["-H", f"Origin: {origin}", "-H", "Content-Type: application/json", "-d", "{}"]
    return sh(*cmd).stdout.strip() or "000"


@check("Unit tests")
def tests():
    r = sh("uv", "run", "pytest", "-q", timeout=600)
    last = (r.stdout.strip().splitlines() or ["no output"])[-1]
    return ("PASS" if r.returncode == 0 else "FAIL"), last


@check("Service runs under launchd")
def service():
    r = sh("launchctl", "list")
    line = next((x for x in r.stdout.splitlines() if LAUNCHD in x), "")
    if not line:
        return "FAIL", f"{LAUNCHD} not loaded"
    pid = line.split()[0]
    code = http_code("http://127.0.0.1:8730/")
    ok = pid != "-" and code == "200"
    return ("PASS" if ok else "FAIL"), f"pid {pid}, start page HTTP {code}"


@check("Every Kit port listens on 127.0.0.1 only")
def loopback_only():
    r = sh("lsof", "-nP", "-iTCP", "-sTCP:LISTEN")
    found, bad = [], []
    for line in r.stdout.splitlines()[1:]:
        m = re.search(r"TCP (\S+):(\d+) \(LISTEN\)", line)
        if m and int(m.group(2)) in PORTS:
            found.append(f"{m.group(1)}:{m.group(2)}")
            if m.group(1) not in ("127.0.0.1", "[::1]"):
                bad.append(f"{m.group(1)}:{m.group(2)}")
    return ("FAIL" if bad or not found else "PASS"), (f"open beyond loopback: {bad}" if bad else ", ".join(sorted(found)))


def own_addresses() -> list[str]:
    out = []
    for iface in ("en0", "en1"):
        ip = sh("ipconfig", "getifaddr", iface).stdout.strip()
        if ip:
            out.append(ip)
    ts = sh(TAILSCALE, "ip", "-4").stdout.strip() if Path(TAILSCALE).exists() else ""
    return out + ([ts] if ts else [])


@check("Not reachable on the home network or the tailnet IP directly")
def not_reachable():
    open_ = []
    addrs = own_addresses()
    for ip in addrs:
        for port in PORTS:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex((ip, port)) == 0:
                    open_.append(f"{ip}:{port}")
    return ("FAIL" if open_ else "PASS"), (f"reachable: {open_}" if open_ else f"refused on {len(addrs)} addresses x {len(PORTS)} ports")


@check("Tailscale serves the pet only, inside the tailnet, Funnel off")
def tailscale():
    if not Path(TAILSCALE).exists():
        return "SKIP", "Tailscale not installed"
    serve = sh(TAILSCALE, "serve", "status").stdout
    funnel = sh(TAILSCALE, "funnel", "status").stdout
    targets = re.findall(r"proxy (\S+)", serve)
    ok = targets == ["http://127.0.0.1:8730"] and "Funnel on" not in serve + funnel and "(tailnet only)" in serve
    return ("PASS" if ok else "FAIL"), f"proxies {targets}; {'tailnet only' if '(tailnet only)' in serve else 'NOT tailnet only'}"


@check("Requests from other sites are refused (Host and Origin checks)")
def host_origin():
    codes = {p: http_code(f"http://127.0.0.1:{p}/", host="evil.example") for p in (8730, 8731)}
    review = http_code("http://127.0.0.1:8732/api/entries/no-such-id", origin="http://evil.example", method="POST")
    review_up = review != "000"
    ok = all(c == "400" for c in codes.values()) and (review == "403" or not review_up)
    return ("PASS" if ok else "FAIL"), f"foreign Host: {codes}; review page foreign Origin: {review if review_up else 'not running'}"


@check("Deleted text is gone from the database file (7 and 30 days)")
def deletion():
    r = sh("uv", "run", "pytest", "-q", "tests/test_deletion_on_disk.py", "tests/test_usage.py", "tests/test_concern.py",
           "-k", "purge or deleted or disk or 30 or 7_days", timeout=120)
    last = (r.stdout.strip().splitlines() or ["no output"])[-1]
    return ("PASS" if r.returncode == 0 else "FAIL"), f"{last} (simulated clock)"


SECRET = re.compile(r"\d{8,10}:[A-Za-z0-9_-]{35}|sk-[A-Za-z0-9]{20,}|BSA[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}")


@check("Repository holds no secrets or child data")
def repo_clean():
    files = sh("git", "ls-files", "--cached", "--others", "--exclude-standard").stdout.split()
    banned = [f for f in files if re.search(r"(settings\.json|\.db|\.sqlite|\.wav|\.m4a|\.mp3|qa_status\.json)$", f)
              and not f.startswith(("src/curiosity_pet/web/", ".claude/"))]  # .claude/ is editor config, not pet data
    hits = []
    for f in files:
        p = ROOT / f
        if p.suffix in (".png", ".jpg", ".pt", ".safetensors", ".bin", ".onnx") or not p.is_file():
            continue
        try:
            if SECRET.search(p.read_text(encoding="utf-8", errors="ignore")):
                hits.append(f)
        except OSError:
            pass
    bad = banned + hits
    return ("FAIL" if bad else "PASS"), (f"check {bad}" if bad else f"{len(files)} files scanned")


@check("Local models present")
def models():
    r = sh("ollama", "list")
    have = r.stdout
    need = ["pet-chat-9b"]
    missing = [m for m in need if m not in have]
    return ("FAIL" if missing else "PASS"), (f"missing {missing}" if missing else "pet-chat-9b in Ollama")


@check("Privacy gate with the real model: 0 leaks")
def privacy_gate():
    r = sh("uv", "run", "python", "evals/privacy_eval.py", timeout=900)
    m = re.search(r"Leaks: (\d+)", r.stdout)
    if not m:
        return "FAIL", "no result"
    tail = r.stdout.strip().splitlines()[-1]
    return ("PASS" if m.group(1) == "0" else "FAIL"), tail


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--full", action="store_true", help="also run the privacy gate with the real model")
    ap.add_argument("--no-tests", action="store_true", help="skip the unit tests")
    args = ap.parse_args()
    if not args.no_tests:
        tests()
    service()
    loopback_only()
    not_reachable()
    tailscale()
    host_origin()
    deletion()
    repo_clean()
    models()
    if args.full:
        privacy_gate()
    failed = [r for r in results if r[0] == "FAIL"]
    print(f"\n{sum(r[0] == 'PASS' for r in results)} passed, {len(failed)} failed, "
          f"{sum(r[0] == 'SKIP' for r in results)} skipped")
    print("Still by hand: phone outside the tailnet, a real Telegram message, reboot recovery, her own recordings.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
