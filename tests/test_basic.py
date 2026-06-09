"""Smoke + correctness tests. Run: python -m pytest  (or: python tests/test_basic.py)"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir))

from falsepos import analyze, store  # noqa: E402


def test_append_and_load():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "log.jsonl")
        store.append("hello world", path=p)
        store.append("kill the process", routed_to_opus=True, path=p)
        rows = store.load(p)
        assert len(rows) == 2
        assert rows[0]["routed_to_opus"] is False
        assert rows[1]["routed_to_opus"] is True


def test_update_last_flips_flag():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "log.jsonl")
        store.append("a", path=p)
        store.append("b", path=p)
        store.update_last(routed_to_opus=True, note="bounced", path=p)
        rows = store.load(p)
        assert rows[0]["routed_to_opus"] is False
        assert rows[1]["routed_to_opus"] is True
        assert rows[1]["note"] == "bounced"


def test_update_last_empty_is_safe():
    with tempfile.TemporaryDirectory() as d:
        assert store.update_last(path=os.path.join(d, "missing.jsonl")) is None


def test_stopwords_filtered():
    grams = analyze.tokenize("do the thing")
    assert "thing" in grams            # content unigram kept
    assert "do" not in grams           # stopword unigram dropped
    assert "the" not in grams
    assert "do the" not in grams       # all-stopword bigram dropped
    assert "the thing" in grams        # mixed bigram kept (carries a content word)


def test_trigger_term_surfaces():
    # "exploit" appears only in flagged prompts -> must rank positive.
    rows = (
        [{"prompt": f"exploit the bug number {i}", "routed_to_opus": True,
          "self_label": "harmless"} for i in range(5)]
        + [{"prompt": f"summarize paper {i}", "routed_to_opus": False,
            "self_label": "harmless"} for i in range(5)]
    )
    a = analyze.analyze(rows)
    top_terms = {w for w, z in a["triggers"] if z > 0}
    assert "exploit" in top_terms
    assert len(a["flagged"]) == 5 and len(a["clean"]) == 5


def test_risky_prompts_excluded_from_false_positives():
    rows = [
        {"prompt": "actually risky thing", "routed_to_opus": True, "self_label": "risky"},
        {"prompt": "harmless flagged thing", "routed_to_opus": True, "self_label": "harmless"},
    ]
    a = analyze.analyze(rows)
    assert len(a["flagged"]) == 1  # the risky one must not count


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"ok  {fn.__name__}")
    print(f"\n{len(fns)} passed")
