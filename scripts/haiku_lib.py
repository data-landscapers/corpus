"""haiku_lib.py — send a set of Haiku requests through the Message Batches API, and read the answers.

The rule is CLAUDE.md → *Models* (R202): Haiku flags, extracts and sorts; a script or a stronger reader
settles. It runs on the plan's monthly API credit, with the key in `~/.claude/corpus-api-key.txt`, never
on the session. Keep a prompt under 100,000 tokens: above that the price is five times higher.

A set is a folder under `prep/haiku/`: `requests-NN.jsonl`, `batches.txt` once sent, `answers.jsonl`
once collected (one `{"id", "answer"}` a line).
"""
import collections, json, os, pathlib, sys, time

REPO = pathlib.Path(os.path.dirname(os.path.abspath(__file__))).parent
KEY = pathlib.Path.home() / ".claude" / "corpus-api-key.txt"
WORK = REPO / "prep" / "haiku"
MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.05, 0.25          # $ per million tokens, batch rate, prompts to 100K
FILE_BYTES = 200_000_000                  # a batch takes 256 MB


def request(cid, system, user, schema, effort="low", max_tokens=3000):
    """`cid` is letters, digits, - and _, at most 64."""
    return {"custom_id": cid, "params": {
        "model": MODEL, "max_tokens": max_tokens, "system": system,
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        "messages": [{"role": "user", "content": user}]}}


def write(name, requests):
    out = WORK / name
    out.mkdir(parents=True, exist_ok=True)
    if (out / "batches.txt").exists():
        sys.exit(f"{name} was already sent")
    f, size, k, n, total = None, 0, 0, 0, 0
    for r in requests:
        line = (json.dumps(r, ensure_ascii=False) + "\n").encode()
        if f is None or size + len(line) > FILE_BYTES:
            if f:
                f.close()
            k, size = k + 1, 0
            f = open(out / f"requests-{k:02d}.jsonl", "wb")
        f.write(line)
        size, total, n = size + len(line), total + len(line), n + 1
    if f:
        f.close()
    print(f"{name}: {n} request(s) in {k} file(s), about {total / 4e6:.2f}M tokens in, "
          f"${total / 4e6 * PRICE_IN + n * 300 / 1e6 * PRICE_OUT:.2f}")
    return n


def client():
    import anthropic
    return anthropic.Anthropic(api_key=KEY.read_text(encoding="utf-8-sig").strip())


def submit(name):
    api, out = client(), WORK / name
    sent = out / "batches.txt"
    if sent.exists():
        sys.exit(f"{name} was already sent")
    for p in sorted(out.glob("requests-*.jsonl")):
        with open(p, encoding="utf-8") as f:
            b = api.messages.batches.create(requests=[json.loads(x) for x in f])
        with open(sent, "a", encoding="utf-8") as f:
            f.write(b.id + "\n")
        print(p.name, b.id, b.processing_status)


def ended(name):
    api = client()
    return all(api.messages.batches.retrieve(b).processing_status == "ended"
               for b in (WORK / name / "batches.txt").read_text(encoding="utf-8").split())


def collect(name, wait=False):
    """{custom_id: answer}, from the API the first time and from `answers.jsonl` after."""
    out = WORK / name
    done = out / "answers.jsonl"
    if done.exists():
        with open(done, encoding="utf-8") as f:
            return {r["id"]: r["answer"] for r in map(json.loads, f)}
    api, ans, tin, tout, fail = client(), {}, 0, 0, collections.Counter()
    for b in (out / "batches.txt").read_text(encoding="utf-8").split():
        while (st := api.messages.batches.retrieve(b)).processing_status != "ended":
            if not wait:
                sys.exit(f"{name}: {st.processing_status}, {st.request_counts}")
            time.sleep(60)
        for r in api.messages.batches.results(b):
            if r.result.type != "succeeded":
                fail[r.result.type] += 1
                continue
            m = r.result.message
            tin, tout = tin + m.usage.input_tokens, tout + m.usage.output_tokens
            try:
                if m.stop_reason != "end_turn":
                    raise ValueError
                ans[r.custom_id] = json.loads(next(x.text for x in m.content if x.type == "text"))
            except (ValueError, StopIteration):
                fail[str(m.stop_reason)] += 1
    with open(done, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps({"id": i, "answer": a}, ensure_ascii=False) + "\n" for i, a in ans.items())
    cost = tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT
    print(f"{name}: {len(ans)} answer(s), failed {dict(fail)}; {tin / 1e6:.2f}M in, {tout / 1e6:.2f}M out, ${cost:.2f}")
    return ans
