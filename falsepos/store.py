"""Where prompts get logged and how we read/update the log.

Default log lives at ~/.falsepos/prompts.jsonl so the auto-capture hook works from
every project without per-repo configuration.
"""
import json
import os

DEFAULT_LOG = os.path.expanduser(os.environ.get("FALSEPOS_LOG", "~/.falsepos/prompts.jsonl"))


def append(prompt, routed_to_opus=False, self_label="harmless", note="", path=DEFAULT_LOG):
    rec = {
        "prompt": prompt,
        "routed_to_opus": bool(routed_to_opus),
        "self_label": self_label,
        "note": note,
    }
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def load(path=DEFAULT_LOG):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def update_last(path=DEFAULT_LOG, **fields):
    """Patch the most recently logged record. Returns the updated record or None."""
    rows = load(path)
    if not rows:
        return None
    rows[-1].update(fields)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows[-1]
