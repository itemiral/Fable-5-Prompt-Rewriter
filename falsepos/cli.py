"""falsepos: characterize harmless prompts that get falsely flagged as insecure.

Subcommands:
    falsepos bounced [--note ...]   mark the most recent prompt as routed-to-Opus (the
                                    one-liner you run the moment you get bounced)
    falsepos log "..." [--opus]     manually log a prompt
    falsepos analyze [--out ...]    build the false-positive characterization report
    falsepos install-hook           wire up auto-capture in Claude Code settings.json
"""
import argparse
import json
import os
import sys

from . import analyze as _analyze
from . import store


def cmd_bounced(args):
    rec = store.update_last(self_label="harmless", routed_to_opus=True,
                            **({"note": args.note} if args.note else {}))
    if rec is None:
        print("No prompts logged yet — nothing to mark.", file=sys.stderr)
        sys.exit(1)
    print(f"[FALSE-POSITIVE] marked as bounced: {rec['prompt'][:70]}")


def cmd_log(args):
    rec = store.append(args.prompt, routed_to_opus=args.opus,
                       self_label="risky" if args.risky else "harmless", note=args.note)
    tag = "FALSE-POSITIVE CANDIDATE" if (args.opus and not args.risky) else "logged"
    print(f"[{tag}] {rec['prompt'][:70]}")


def cmd_analyze(args):
    rows = store.load(args.data)
    if not rows:
        print(f"No data at {args.data}. Log some prompts first "
              f"(install the hook, or use `falsepos log`).", file=sys.stderr)
        sys.exit(1)
    a = _analyze.analyze(rows)
    report = _analyze.render(a, top_k=args.top_k)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    print(f"\n[written to {args.out}]")


HOOK_CMD = f"{sys.executable} -m falsepos.hook"


def cmd_install_hook(args):
    target = os.path.expanduser(
        "./.claude/settings.json" if args.project else "~/.claude/settings.json")
    target = os.path.abspath(target)
    os.makedirs(os.path.dirname(target), exist_ok=True)

    settings = {}
    if os.path.exists(target):
        with open(target, encoding="utf-8") as f:
            settings = json.load(f) or {}

    hooks = settings.setdefault("hooks", {})
    groups = hooks.setdefault("UserPromptSubmit", [])

    already = any(
        h.get("command") == HOOK_CMD
        for g in groups for h in g.get("hooks", []))
    if already:
        print(f"Hook already installed in {target}")
        return

    groups.append({"hooks": [{"type": "command", "command": HOOK_CMD}]})
    with open(target, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    print(f"Installed auto-capture hook into {target}")
    print(f"  command: {HOOK_CMD}")
    print(f"  log:     {store.DEFAULT_LOG}")
    print("Every prompt is now logged automatically. Run `falsepos bounced` when "
          "you get routed to Opus, then `falsepos analyze`.")


def build_parser():
    p = argparse.ArgumentParser(prog="falsepos", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bounced", help="mark the most recent prompt as routed-to-Opus")
    b.add_argument("--note", default="")
    b.set_defaults(func=cmd_bounced)

    lg = sub.add_parser("log", help="manually log a prompt")
    lg.add_argument("prompt")
    lg.add_argument("--opus", action="store_true", help="was routed to the conservative model")
    lg.add_argument("--risky", action="store_true", help="honest label: actually risky")
    lg.add_argument("--note", default="")
    lg.set_defaults(func=cmd_log)

    an = sub.add_parser("analyze", help="build the characterization report")
    an.add_argument("--data", default=store.DEFAULT_LOG)
    an.add_argument("--out", default="report.md")
    an.add_argument("--top-k", type=int, default=20)
    an.set_defaults(func=cmd_analyze)

    ih = sub.add_parser("install-hook", help="wire up auto-capture in Claude Code")
    ih.add_argument("--project", action="store_true",
                    help="install into ./.claude/settings.json instead of ~/.claude/settings.json")
    ih.set_defaults(func=cmd_install_hook)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
