"""Claude Code UserPromptSubmit hook: silently auto-log every prompt.

Reads the hook payload (JSON) from stdin, appends the prompt to the log with
routed_to_opus=False by default, and exits 0 producing no output (so nothing is
injected into the model's context). When you get bounced to the conservative model,
run `falsepos bounced` to flip the most recent entry.

Never raises into the user's session: any error is swallowed and we exit 0.
"""
import json
import sys

from . import store


def main():
    try:
        payload = json.load(sys.stdin)
        prompt = (payload.get("prompt") or "").strip()
        if prompt:
            store.append(prompt, routed_to_opus=False, self_label="harmless")
    except Exception:
        pass  # logging must never break the user's session
    sys.exit(0)


if __name__ == "__main__":
    main()
