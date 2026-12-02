"""
Checks your progress against the local PacketPost server.

    python check.py           show what the server has recorded
    python check.py --reset   wipe server data (same token) for a fresh run

Uses a debug endpoint that is not part of the exercise.
"""

import os
import sys

import requests

BASE = os.environ.get("PACKETPOST_SERVER", "http://localhost:8000")

# Packages whose first label is expired, so they legitimately need 2 labels.
NEEDS_TWO_LABELS = {"pkg_009", "pkg_019"}


def main():
    try:
        if "--reset" in sys.argv:
            requests.post(f"{BASE}/_debug/reset", json={}, timeout=5)
            print("Server data reset. Your token still works.")
            return
        state = requests.get(f"{BASE}/_debug/state", timeout=5).json()
    except requests.ConnectionError:
        print(f"Could not reach the server at {BASE}. Is server/server.py running?")
        return

    total = state["total_packages"]
    shipped = state["shipped"]
    labels = state["labels_per_package"]

    print(f"Shipped: {len(shipped)}/{total}")
    notShipped = [f"pkg_{i:03d}" for i in range(1, total + 1) if f"pkg_{i:03d}" not in shipped]
    if notShipped:
        print(f"  Not shipped yet: {', '.join(notShipped)}")

    print(f"Labels created: {sum(labels.values())} (minimum possible: {total + len(NEEDS_TWO_LABELS)})")
    extra = []
    for pid, n in sorted(labels.items()):
        allowed = 2 if pid in NEEDS_TWO_LABELS else 1
        if n > allowed:
            extra.append(f"{pid} ({n})")
    if extra:
        print(f"  More labels than needed: {', '.join(extra)}")

    if state["manifests"]:
        print(f"Manifest accepted: {state['manifests'][-1]}")
    else:
        print("Manifest: not submitted yet")

    if len(shipped) == total and not extra:
        print("\nParts 1 to 3 look complete.")


if __name__ == "__main__":
    main()
