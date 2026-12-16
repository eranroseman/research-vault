"""Keep the HCI consultant on the passages supplied in its prompt."""

import json
import sys


def main() -> None:
    call = json.load(sys.stdin)
    if call.get("agent_type") == "experiment-proposal:hci-researcher":
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "Use only the passages supplied in the consultation.",
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
