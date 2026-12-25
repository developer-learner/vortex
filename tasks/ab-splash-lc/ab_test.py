"""A/B speed + quality test of two Vortex Splash entries for Qwen4-35B-A3B.

Stdlib only (macOS /usr/bin/python3). Loads each entry through Vortex, tests it
directly on its port, unloads it, and writes results-<timestamp>.json/.md here.

Quality runs use thinking off + temperature 0, so with lossless DFlash2 drafting
the only thing that can change the output between A and B is the KV-cache
precision (int8 vs bf16). Speed runs put a fresh nonce at the start of every
prompt so no run reuses another's prompt cache.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

VORTEX = "http://127.0.0.1:9000"
MODEL = "local/qwen4-35b-a3b"
ENTRIES = [("qwen4-35b-a3b-splash", 8301), ("qwen4-35b-a3b-splash-lc", 8302)]
RUNS = 3
HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / "src" / "vortex"


# ---------------------------------------------------------------- http helpers
def _req(method, url, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method,
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read() or b"{}")


def vortex_ok():
    try:
        return _req("GET", VORTEX + "/api/status", timeout=5)
    except Exception:
        return None


def wait_op(op_id, want, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        snap = _req("GET", f"{VORTEX}/api/operations/{op_id}")
        if snap["state"] == want:
            return snap
        if snap["state"] == "error":
            raise RuntimeError(f"operation error: {snap.get('message')}")
        time.sleep(2)
    raise RuntimeError(f"timed out waiting for {want}")


def load(pid):
    try:
        res = _req("POST", f"{VORTEX}/api/models/{pid}/load")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"load refused ({e.code}): {e.read().decode()[:400]}")
    return wait_op(res["operation"], "ready")


def unload(pid):
    try:
        res = _req("POST", f"{VORTEX}/api/models/{pid}/unload")
        wait_op(res["operation"], "unloaded", timeout=120)
    except Exception as e:
        print(f"   (unload {pid}: {e})")


def chat_stream(port, messages, max_tokens, thinking=False, temperature=0.0):
    """Streamed completion. Returns dict with ttft, total, prompt/completion tokens, text."""
    body = {
        "model": MODEL, "messages": messages, "max_tokens": max_tokens,
        "temperature": temperature, "stream": True,
        "stream_options": {"include_usage": True},
    }
    if not thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    r = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                               data=json.dumps(body).encode(), method="POST",
                               headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    t_first = None
    chunks, text, usage = 0, [], None
    with urllib.request.urlopen(r, timeout=1800) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                ev = json.loads(payload)
            except ValueError:
                continue
            if ev.get("usage"):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                d = ch.get("delta") or {}
                piece = (d.get("content") or "") + (d.get("reasoning_content") or "")
                if piece:
                    if t_first is None:
                        t_first = time.perf_counter()
                    chunks += 1
                    if d.get("content"):
                        text.append(d["content"])
    t_end = time.perf_counter()
    pt = (usage or {}).get("prompt_tokens")
    ct = (usage or {}).get("completion_tokens") or chunks
    ttft = (t_first or t_end) - t0
    gen = t_end - (t_first or t_end)
    return {
        "ttft_s": round(ttft, 3),
        "prompt_tokens": pt,
        "completion_tokens": ct,
        "prefill_tps": round(pt / ttft, 1) if pt and ttft > 0 else None,
        "decode_tps": round((ct - 1) / gen, 1) if gen > 0 and ct > 1 else None,
        "text": "".join(text),
    }


# ---------------------------------------------------------------- workloads
SHORT = ("Write a Python module implementing a thread-safe LRU cache class with get, put, "
         "delete and a max-size argument, plus a short docstring for each method.")


def long_context():
    parts, size = [], 0
    for p in sorted(SRC.glob("*.py")):
        t = p.read_text(errors="replace")
        parts.append(f"# ===== file: {p.name} =====\n{t}")
        size += len(t)
        if size > 60000:  # ~18-20K tokens of code
            break
    return "\n\n".join(parts)


LONG_ASK = ("Above is a Python codebase. Add a new HTTP route GET /api/models/{public_id}/health "
            "to the FastAPI app that returns whether that model's port answers /v1/models within "
            "2 seconds. Show the full new function and where it is registered, then list any "
            "imports you added.")

DETERMINISM = ("Explain, in about 150 words, why a mixture-of-experts model can generate tokens "
               "faster than a dense model with the same total parameter count.")

TASKS = [
    ("merge_intervals", "merge_intervals(intervals: list[list[int]]) -> list[list[int]]: merge overlapping or touching closed intervals and return them sorted by start.",
     "assert merge_intervals([[1,3],[2,6],[8,10],[15,18]])==[[1,6],[8,10],[15,18]]\nassert merge_intervals([[1,4],[4,5]])==[[1,5]]\nassert merge_intervals([])==[]\nassert merge_intervals([[5,7],[1,2]])==[[1,2],[5,7]]"),
    ("roman_to_int", "roman_to_int(s: str) -> int: convert a valid Roman numeral to an integer.",
     "assert roman_to_int('III')==3\nassert roman_to_int('LVIII')==58\nassert roman_to_int('MCMXCIV')==1994\nassert roman_to_int('CDXLIV')==444"),
    ("balanced", "balanced(s: str) -> bool: True if every (), [] and {} in s is correctly nested and closed; other characters are ignored.",
     "assert balanced('a(b[c]{d}e)f')\nassert not balanced('([)]')\nassert balanced('')\nassert not balanced('((')\nassert not balanced('}')"),
    ("top_k_words", "top_k_words(text: str, k: int) -> list[str]: the k most frequent words (case-insensitive, words are runs of letters a-z), ties broken alphabetically, returned lowercase.",
     "assert top_k_words('b a c a b a', 2)==['a','b']\nassert top_k_words('The the THE cat. Cat dog', 2)==['the','cat']\nassert top_k_words('x y z', 2)==['x','y']"),
    ("parse_duration", "parse_duration(s: str) -> int: parse strings like '1h30m15s', '45m', '2h', '90s' into total seconds; raise ValueError on empty or malformed input.",
     "assert parse_duration('1h30m15s')==5415\nassert parse_duration('45m')==2700\nassert parse_duration('90s')==90\ntry:\n    parse_duration('abc'); raise SystemExit(1)\nexcept ValueError: pass\ntry:\n    parse_duration(''); raise SystemExit(1)\nexcept ValueError: pass"),
    ("flatten", "flatten(x) -> list: flatten arbitrarily nested lists and tuples into one list; strings are atoms and must not be split.",
     "assert flatten([1,[2,(3,[4])],'ab',[[]]])==[1,2,3,4,'ab']\nassert flatten([])==[]\nassert flatten(['xy',['z']])==['xy','z']"),
    ("compare_versions", "compare_versions(a: str, b: str) -> int: compare dotted version strings numerically; return -1, 0 or 1; missing parts count as 0.",
     "assert compare_versions('1.2.10','1.2.9')==1\nassert compare_versions('1.0','1.0.0')==0\nassert compare_versions('0.9','1')==-1\nassert compare_versions('2.0.1','2.0.1')==0"),
    ("rotate", "rotate(m: list[list[int]]) -> list[list[int]]: return a new matrix rotated 90 degrees clockwise; works for non-square matrices; do not modify the input.",
     "a=[[1,2,3],[4,5,6]]\nassert rotate(a)==[[4,1],[5,2],[6,3]]\nassert a==[[1,2,3],[4,5,6]]\nassert rotate([[1]])==[[1]]\nassert rotate([])==[]"),
    ("dedupe_ci", "dedupe_ci(items: list[str]) -> list[str]: remove case-insensitive duplicates, keeping the first occurrence and its original casing, preserving order.",
     "assert dedupe_ci(['A','b','a','B','c'])==['A','b','c']\nassert dedupe_ci([])==[]"),
    ("chunked", "chunked(seq, n: int) -> list[list]: split seq into consecutive lists of length n (last may be shorter); raise ValueError if n < 1.",
     "assert chunked([1,2,3,4,5],2)==[[1,2],[3,4],[5]]\nassert chunked([],3)==[]\ntry:\n    chunked([1],0); raise SystemExit(1)\nexcept ValueError: pass"),
]


def run_task(port, name, spec, tests):
    prompt = (f"Write a Python 3.9-compatible function {spec}\n"
              "Reply with exactly one ```python code block containing the function and any imports. No tests, no explanation.")
    r = chat_stream(port, [{"role": "user", "content": prompt}], 2048)
    blocks = re.findall(r"```(?:python)?\n(.*?)```", r["text"], re.S)
    code = blocks[-1] if blocks else r["text"]
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write("from __future__ import annotations\n" + code + "\n\n" + tests + "\n")
        path = f.name
    try:
        p = subprocess.run([sys.executable, path], capture_output=True, text=True, timeout=15)
        ok = p.returncode == 0
        err = (p.stderr or "")[-300:]
    except subprocess.TimeoutExpired:
        ok, err = False, "timeout"
    finally:
        os.unlink(path)
    return {"task": name, "pass": ok, "error": None if ok else err, "code": code}


def median(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def test_entry(pid, port):
    out = {"entry": pid, "port": port}
    print(f"\n== {pid} (:{port})")
    print("   loading ...", flush=True)
    t0 = time.time()
    load(pid)
    out["load_s"] = round(time.time() - t0, 1)
    print(f"   ready in {out['load_s']} s; warm-up", flush=True)
    chat_stream(port, [{"role": "user", "content": "Say OK."}], 8)

    ctx = long_context()
    for label, build, mt in [
        ("short", lambda n: [{"role": "user", "content": f"[{n}] {SHORT}"}], 512),
        ("long", lambda n: [{"role": "user", "content": f"[{n}]\n{ctx}\n\n{LONG_ASK}"}], 768),
    ]:
        runs = []
        for i in range(RUNS):
            r = chat_stream(port, build(uuid.uuid4().hex), mt)
            r.pop("text")
            runs.append(r)
            print(f"   {label} run {i+1}: ttft {r['ttft_s']}s  prefill {r['prefill_tps']}  decode {r['decode_tps']} tok/s  ({r['completion_tokens']} tok)", flush=True)
        out[label] = {
            "runs": runs,
            "median_decode_tps": median([r["decode_tps"] for r in runs]),
            "median_prefill_tps": median([r["prefill_tps"] for r in runs]),
            "median_ttft_s": median([r["ttft_s"] for r in runs]),
            "prompt_tokens": runs[0]["prompt_tokens"],
        }

    a = chat_stream(port, [{"role": "user", "content": DETERMINISM}], 300)["text"]
    b = chat_stream(port, [{"role": "user", "content": DETERMINISM}], 300)["text"]
    out["deterministic"] = a == b
    out["determinism_sample"] = a
    print(f"   same output twice at temp 0: {out['deterministic']}", flush=True)

    res = []
    for name, spec, tests in TASKS:
        r = run_task(port, name, spec, tests)
        res.append(r)
        print(f"   task {name}: {'PASS' if r['pass'] else 'FAIL'}", flush=True)
    out["tasks"] = res
    out["tasks_passed"] = sum(r["pass"] for r in res)
    return out


def main():
    st = vortex_ok()
    if st is None:
        sys.exit("Vortex is not answering on :9000. Start it, then rerun.")
    # Vortex keeps the catalog it read at startup and rewrites catalog.local.json
    # from that copy, so a hand-edited entry only exists after a restart.
    cat = json.dumps(_req("GET", VORTEX + "/api/catalog"))
    missing = [pid for pid, _ in ENTRIES if f'"{pid}"' not in cat]
    if missing:
        print(f"Vortex has not read {missing} yet; restarting Vortex (this unloads running models) ...", flush=True)
        try:
            _req("POST", VORTEX + "/api/restart", timeout=120)
        except Exception as e:
            print(f"   restart call: {e}")
        time.sleep(5)
        t0 = time.time()
        while time.time() - t0 < 120:
            st = vortex_ok()
            if st is not None and all(f'"{pid}"' in json.dumps(_req("GET", VORTEX + "/api/catalog")) for pid, _ in ENTRIES):
                break
            time.sleep(2)
        else:
            sys.exit("Vortex did not come back with both entries; restart it by hand and rerun.")
        print("   Vortex restarted with both entries.", flush=True)
    before = {m["id"] for m in st.get("loaded", [])}
    print("Loaded before test:", sorted(before) or "nothing")
    results, errors = [], {}
    for pid, port in ENTRIES:
        try:
            results.append(test_entry(pid, port))
        except Exception as e:
            errors[pid] = str(e)
            print(f"   ERROR: {e}")
        if pid not in before:
            unload(pid)
        time.sleep(45)  # let the machine cool between the two runs

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    data = {"timestamp": ts, "results": results, "errors": errors,
            "note": "thinking off for all runs; quality tasks at temperature 0"}
    (HERE / f"results-{ts}.json").write_text(json.dumps(data, indent=2))

    lines = [f"# Splash A/B {ts}", "",
             "| | " + " | ".join(r["entry"] for r in results) + " |",
             "|---|" + "---|" * len(results)]
    def row(label, fn):
        lines.append(f"| {label} | " + " | ".join(str(fn(r)) for r in results) + " |")
    row("short decode tok/s", lambda r: r["short"]["median_decode_tps"])
    row("Long-prompt (~18K tok) prefill tok/s", lambda r: r["long"]["median_prefill_tps"])
    row("Long-prompt decode tok/s", lambda r: r["long"]["median_decode_tps"])
    row("Long-prompt time to first token (s)", lambda r: r["long"]["median_ttft_s"])
    row("same output twice", lambda r: r["deterministic"])
    row(f"coding tasks passed /{len(TASKS)}", lambda r: r["tasks_passed"])
    row("load time (s)", lambda r: r["load_s"])
    if errors:
        lines += ["", "Errors:"] + [f"- {k}: {v}" for k, v in errors.items()]
    md = "\n".join(lines)
    (HERE / f"results-{ts}.md").write_text(md + "\n")
    print("\n" + md + f"\n\nSaved: {HERE}/results-{ts}.json")


if __name__ == "__main__":
    main()
