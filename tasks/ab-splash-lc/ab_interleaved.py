"""Interleaved A/B with BOTH Splash entries loaded at once.

Rounds alternate the order (A,B then B,A ...) so heat and background load hit
both equally. Each round, per entry: one short coding prompt, one ~18K-token
prompt, and four short coding prompts at once (total tok/s). Thinking off,
temperature 0, fresh nonce per prompt (no cache reuse).
Usage: /usr/bin/python3 ~/dev/vortex/tasks/ab-splash-lc/ab_interleaved.py [rounds]
"""
from __future__ import annotations

import json
import statistics
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ab_test import ENTRIES, LONG_ASK, SHORT, VORTEX, _req, chat_stream, load, long_context, vortex_ok  # noqa: E402

HERE = Path(__file__).resolve().parent
ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 6
PARALLEL_PROMPTS = [
    "Write a Python function that parses an ISO-8601 duration like P3DT4H5M into seconds, with docstring and tests.",
    "Write a Python class implementing a token-bucket rate limiter with refill rate and burst size, with docstrings.",
    "Write a Python function that merges two sorted linked lists, plus a small Node class and three asserts.",
    "Write a Python CLI using argparse that counts lines, words and bytes in files given as arguments.",
]


def concurrent4(port):
    results = [None] * 4

    def one(i):
        msg = [{"role": "user", "content": f"[{uuid.uuid4().hex}] {PARALLEL_PROMPTS[i]}"}]
        results[i] = chat_stream(port, msg, 512)

    t0 = time.perf_counter()
    ts = [threading.Thread(target=one, args=(i,)) for i in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    wall = time.perf_counter() - t0
    tok = sum(r["completion_tokens"] for r in results)
    return round(tok / wall, 1)


def main():
    st = vortex_ok()
    if st is None:
        sys.exit("Vortex is not answering on :9000.")
    loaded = {m["id"] for m in st.get("loaded", [])}
    for pid, _ in ENTRIES:
        if pid not in loaded:
            print(f"loading {pid} ...", flush=True)
            load(pid)
    ctx = long_context()
    for pid, port in ENTRIES:  # warm both
        chat_stream(port, [{"role": "user", "content": "Say OK."}], 8)

    data = {pid: {"short": [], "long_decode": [], "long_prefill": [], "par4": []} for pid, _ in ENTRIES}
    for rnd in range(ROUNDS):
        order = ENTRIES if rnd % 2 == 0 else list(reversed(ENTRIES))
        for pid, port in order:
            s = chat_stream(port, [{"role": "user", "content": f"[{uuid.uuid4().hex}] {SHORT}"}], 512)
            l = chat_stream(port, [{"role": "user", "content": f"[{uuid.uuid4().hex}]\n{ctx}\n\n{LONG_ASK}"}], 768)
            p = concurrent4(port)
            d = data[pid]
            d["short"].append(s["decode_tps"]); d["long_decode"].append(l["decode_tps"])
            d["long_prefill"].append(l["prefill_tps"]); d["par4"].append(p)
            print(f"round {rnd+1} {pid:28s} short {str(s['decode_tps']):>6}  long {str(l['decode_tps']):>6}  "
                  f"prefill {str(l['prefill_tps']):>7}  4-at-once {p:>6} tok/s", flush=True)
            time.sleep(10)

    def med(x):
        x = [v for v in x if v is not None]
        return round(statistics.median(x), 1) if x else None

    def rng(x):
        x = [v for v in x if v is not None]
        return f"{min(x):.0f}-{max(x):.0f}" if x else "-"

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    names = [pid for pid, _ in ENTRIES]
    lines = [f"# Interleaved A/B {ts} ({ROUNDS} rounds, both loaded)", "",
             "| median (range) tok/s | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for key, label in [("short", "one request, short prompt"), ("long_decode", "one request, ~18K prompt, writing"),
                       ("long_prefill", "~18K prompt, reading"), ("par4", "four requests at once, total")]:
        lines.append(f"| {label} | " + " | ".join(f"{med(data[n][key])} ({rng(data[n][key])})" for n in names) + " |")
    md = "\n".join(lines)
    (HERE / f"interleaved-{ts}.json").write_text(json.dumps(data, indent=2))
    (HERE / f"interleaved-{ts}.md").write_text(md + "\n")
    print("\n" + md + f"\n\nSaved: {HERE}/interleaved-{ts}.md")


if __name__ == "__main__":
    main()
