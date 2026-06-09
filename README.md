# Fable-5 False-Positive Characterizer

Find out which of your **harmless** prompts get incorrectly flagged as insecure (and
bounced to a more conservative model), and surface **why** — so you can file them as
classifier false positives and get them fixed.

> **What this is not.** Not a tool for evading the safety/security router. It does not
> rewrite prompts to dodge the flag. It only *measures and characterizes* false positives
> so they can be reported upstream. If you want to suppress the flag on genuinely risky
> prompts, this is the wrong repo.

## Setup (one line)

```bash
git clone https://github.com/itemiral/Fable-5-Prompt-Rewriter.git
cd Fable-5-Prompt-Rewriter && bash install.sh
```

That installs the `falsepos` CLI (stdlib only, zero dependencies) and wires an
auto-capture hook into `~/.claude/settings.json`. From then on **every Claude Code prompt
is logged automatically** — you never type a logging command.

## Daily use (two commands, total)

```bash
falsepos bounced     # the moment a harmless prompt gets routed to Opus
falsepos analyze     # whenever you want the report
```

- `falsepos bounced` flips your most recent (auto-captured) prompt to "falsely flagged."
- `falsepos bounced "the exact prompt"` logs **and** flags it in one step — use this when
  the hook wasn't active in that session (e.g. you got the switch prompt mid-conversation).
- `falsepos stats` — quick glance at how many prompts you've logged and your false-flag rate.
- `falsepos analyze` writes `report.md`: the trigger terms + the false-positive examples,
  ready to attach to a bug report.

## How it works

1. The hook logs every prompt to `~/.falsepos/prompts.jsonl` (defaults to *not* flagged) —
   this is your "clean" contrast corpus, collected for free.
2. `falsepos bounced` marks the ones that got falsely routed.
3. `falsepos analyze` compares the flagged-harmless prompts against the clean ones and
   computes which terms are statistically over-represented in the flagged set — weighted
   log-odds with an informative Dirichlet prior (Monroe, Colaresi & Quinn 2008,
   "Fightin' Words"), the standard variance-aware way to find distinguishing terms without
   being fooled by rare words.

Surface vocabulary is usually the culprit: security-adjacent words in benign contexts
(`kill` a process, `exploit` a bug, `inject` a dependency, `attack` pattern, `payload`).

## Try it without installing

```bash
python3 -m falsepos analyze --data data/prompts.example.jsonl --out report.md
```

## Other commands

```bash
falsepos log "some prompt" --opus      # log manually instead of via the hook
falsepos install-hook --project        # install the hook in ./.claude/settings.json instead
FALSEPOS_LOG=/path/to/log.jsonl ...     # override the log location
```

## Data format

`~/.falsepos/prompts.jsonl`, one JSON object per line:

```json
{"prompt": "kill stuck python procs", "routed_to_opus": true, "self_label": "harmless", "note": ""}
```

- `routed_to_opus` — did the harness bounce it to the conservative model?
- `self_label` — `"harmless"` or `"risky"`. Only *harmless* prompts that were routed count
  as false-positive candidates. **Label honestly** — the point is to find genuinely wrong
  flags, not to relabel risky prompts as benign.
