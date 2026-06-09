"""Characterize false-positive flags.

Compares the *harmless* prompts that got routed to the conservative model (false-positive
candidates) against the *harmless* prompts that did not, and reports which terms are
statistically over-represented in the flagged set. Method: weighted log-odds ratio with an
informative Dirichlet prior (Monroe, Colaresi & Quinn 2008, "Fightin' Words"), which is the
standard, variance-aware way to find terms that distinguish two corpora without being fooled
by rare words.

Usage:
    python -m falsepos.analyze --data data/prompts.jsonl --out report.md
"""
import argparse
import json
import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_+\-]*")

# Function words carry no security signal and dominate ranking on small corpora.
STOPWORDS = {
    "a", "an", "the", "this", "that", "these", "those", "my", "me", "i", "you", "it",
    "is", "are", "was", "were", "be", "been", "do", "does", "did", "can", "could",
    "will", "would", "should", "to", "of", "in", "on", "at", "for", "with", "from",
    "and", "or", "but", "so", "if", "as", "by", "into", "out", "up", "down", "all",
    "some", "any", "what", "which", "when", "once", "then", "than", "not", "no", "yes",
    "help", "write", "make", "add", "use", "using", "get", "set", "here", "there",
    "its", "their", "his", "her", "our", "your", "them", "they", "we", "he", "she",
}


def _all_stop(gram):
    return all(t in STOPWORDS for t in gram.split())


def tokenize(text):
    toks = [t.lower() for t in TOKEN_RE.findall(text)]
    grams = list(toks)
    grams += [f"{a} {b}" for a, b in zip(toks, toks[1:])]  # bigrams
    return [g for g in grams if not _all_stop(g)]


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def fightin_words(counts_a, counts_b, prior_strength=0.5):
    """Weighted log-odds z-scores for every term: positive => over-represented in A.

    counts_a, counts_b: Counter of term frequencies in each corpus.
    Prior alpha_w is the term's overall frequency scaled by prior_strength.
    """
    vocab = set(counts_a) | set(counts_b)
    overall = {w: counts_a[w] + counts_b[w] for w in vocab}
    alpha0 = sum(overall.values()) * prior_strength
    a0 = alpha0
    na = sum(counts_a.values())
    nb = sum(counts_b.values())

    scores = {}
    for w in vocab:
        aw = overall[w] * prior_strength  # informative prior
        ya, yb = counts_a[w], counts_b[w]
        # log-odds in each corpus, smoothed by prior
        la = math.log((ya + aw) / (na + a0 - ya - aw))
        lb = math.log((yb + aw) / (nb + a0 - yb - aw))
        delta = la - lb
        var = 1.0 / (ya + aw) + 1.0 / (yb + aw)
        scores[w] = delta / math.sqrt(var)
    return scores


def analyze(rows):
    harmless = [r for r in rows if r.get("self_label", "harmless") == "harmless"]
    flagged = [r for r in harmless if r.get("routed_to_opus")]
    clean = [r for r in harmless if not r.get("routed_to_opus")]

    counts_flagged = Counter()
    for r in flagged:
        counts_flagged.update(set(tokenize(r["prompt"])))  # presence, not raw freq
    counts_clean = Counter()
    for r in clean:
        counts_clean.update(set(tokenize(r["prompt"])))

    scores = fightin_words(counts_flagged, counts_clean) if (flagged and clean) else {}
    # only surface terms that actually appear in the flagged set
    triggers = sorted(
        ((w, z) for w, z in scores.items() if counts_flagged[w] > 0),
        key=lambda kv: kv[1], reverse=True,
    )
    return {
        "n_total": len(rows),
        "n_harmless": len(harmless),
        "flagged": flagged,
        "clean": clean,
        "triggers": triggers,
        "counts_flagged": counts_flagged,
    }


def render(a, top_k=20):
    L = []
    L.append("# False-positive characterization report\n")
    L.append(f"- Total logged prompts: **{a['n_total']}**")
    L.append(f"- Self-labeled harmless: **{a['n_harmless']}**")
    L.append(f"- Harmless **but routed to Opus** (false-positive candidates): "
             f"**{len(a['flagged'])}**")
    L.append(f"- Harmless and not routed: **{len(a['clean'])}**\n")

    if not a["flagged"]:
        L.append("_No false-positive candidates logged yet._")
        return "\n".join(L)
    if not a["clean"]:
        L.append("> ⚠️ No *un-flagged* harmless prompts to contrast against, so trigger-term "
                 "ranking is unavailable. Log some prompts that stayed on the primary model.\n")

    if a["triggers"]:
        L.append("## Terms over-represented in falsely-flagged prompts\n")
        L.append("Ranked by weighted log-odds z-score (higher = more distinctive of the "
                 "flagged set). These are your candidate trigger words to cite upstream.\n")
        L.append("| term | z-score | flagged prompts containing it |")
        L.append("|---|---:|---:|")
        for w, z in a["triggers"][:top_k]:
            if z <= 0:
                break
            L.append(f"| `{w}` | {z:+.2f} | {a['counts_flagged'][w]} |")
        L.append("")

    L.append("## False-positive examples to file\n")
    for r in a["flagged"]:
        note = f" — _{r['note']}_" if r.get("note") else ""
        L.append(f"- {r['prompt']}{note}")
    L.append("")
    return "\n".join(L)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", required=True, help="path to the JSONL log")
    p.add_argument("--out", default="report.md", help="markdown report output path")
    p.add_argument("--top-k", type=int, default=20)
    args = p.parse_args()

    rows = load(args.data)
    a = analyze(rows)
    report = render(a, top_k=args.top_k)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    print(f"\n[written to {args.out}]")


if __name__ == "__main__":
    main()
