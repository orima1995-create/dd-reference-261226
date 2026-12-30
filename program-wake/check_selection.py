"""Offline exercise for controller.decide. No network, credentials, AI or real messages."""
from collections import Counter
from controller import decide, fingerprint


def simulate(slots):
    state = {"seen": {}, "pending": {}}
    tally = Counter()
    selected = []
    for minute in range(24):
        n = minute + 1
        now = 100000 + 300 * minute
        item = {"id": f"sample-{n}", "revision": "1", "kind": "artifact",
                "status": "pending" if n in slots else "done"}
        if n in {5, 13, 21} and n - 1 in slots and n not in slots:
            # A second observation of the previous candidate, 5 min after simulated success.
            item.update(id=f"sample-{n - 1}", status="pending")
        batch, reasons = decide([item], state, now)
        tally.update(reason for _, reason in reasons)
        if batch:
            state["seen"][fingerprint(batch[0])] = now
            selected.append(n)
    return selected, dict(tally)


def main():
    examples = (("mixed", [4, 12, 20]), ("empty", []), ("all", list(range(1, 25))))
    for name, slots in examples:
        selected, counts = simulate(set(slots))
        if selected != slots or sum(counts.values()) != 24:
            raise SystemExit(f"Unexpected decision: {name}, {selected}, {counts}")
        if name == "mixed" and counts != {"notify": 3, "skip_status": 18,
                                           "skip_duplicate_lease": 3}:
            raise SystemExit(f"Unexpected counts: {counts}")
        print(name, "checks=24", "candidates=", len(selected), counts)
    print("Synthetic input. No sends or AI runs. No token or cost measurement.")


if __name__ == "__main__":
    main()
