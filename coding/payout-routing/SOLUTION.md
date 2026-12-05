# Payout Routing: how to run this round with an AI agent

**Setting:** HackerRank, blank editor, an AI agent writes the code (see [../README.md](../README.md) for the loop and
the rubric). This guide gives, for each part:
- what to clarify
- the design to say out loud
- a prompt to give the agent
- **what to check in its output**
- your own tests
- reference code

The reference code passes every test: Part 1 11/11, Part 2 20/20, Part 3 28/28 (including the 10,000-payout cases).

> Practise in order. Don't read Part N+1 here until Part N passes.

---

## Part 1: route payouts evenly

### Read and clarify (no agent yet)
**Say back:** "For each payout in order, I find its route, which is its country and currency, and keep only the
partners that are up. I give it to the one with the fewest payouts on that route so far, ties going to whoever is
first in the route's list, and add one to their count. If the route doesn't exist or everyone's down, it's None."

Rules list:
- counts are **per route**: a partner's GB/GBP payouts don't count on GB/USD
- ties go by **routing order**, not by name
- a partner missing from `availability` counts as **up**. Only an explicit `False` means down
- an unknown route can mean an unknown country (`FR`), **or** a known country with an unknown currency (`GB/EUR`). Both give `None`
- a payout that gets `None` changes no counts
- availability is global: if a partner is down, it's down on every route

**Ask the interviewer:** "Return a list in the same order as the payouts, with None for unroutable ones?" "Is
availability fixed for the whole call?" (Yes.)

### Design (say it)
"One function, one loop. A dict keyed by `(country, currency)` holds each route's own `{partner: count}`. For each
payout: get the partner list with `.get` so unknown routes give an empty list, filter by availability, and pick the
eligible partner with the smallest count. `min` returns the first one on a tie, and the list is already in routing
order, so that handles ties."

### Prompt
> Write `route_payouts(routing_tree, availability, payouts)` returning a list with one partner name or None per payout.
> `routing_tree` is country → currency → list of partners in routing order. `availability` is partner → bool, and a
> missing partner means available. Keep `counts`, a dict from `(country, currency)` to a dict of partner → number of
> payouts. For each payout:
> - get the partners with `routing_tree.get(country, {}).get(currency, [])`
> - keep those where `availability.get(p, True)`
> - if none are left, append None and don't count anything
> - otherwise pick `min(eligible, key=count on this route, default 0)`, add 1 to its count, and append it
>
> One function, no classes.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `counts[partner]` with no route key | Counts are shared across routes | "Counts are per route. Key them by (country, currency)." |
| `sorted(eligible)` or `min(..., key=(count, name))` | Ties broken alphabetically | "Ties go by routing order. Plain `min` over the list already does that." |
| `availability[p]` | KeyError for a partner that isn't listed | "Missing means available: `.get(p, True)`." |
| `if availability.get(p):` | A missing partner counts as **down** | "Default to True." |
| `routing_tree[country][currency]` | KeyError for FR, or for GB/EUR | "Use `.get` on both levels." |
| Counting before the None check | Unroutable payouts change the counts | "Count only when a partner is picked." |
| A `Router` class, a heap, an `itertools.cycle` round-robin | More than needed. Round-robin also breaks when a partner is down | "A count dict plus `min` is enough." |

### Your tests
```python
tree = {"GB": {"GBP": ["barclays", "hsbc"], "USD": ["hsbc", "barclays"]}}
pays = [{"id": i, "country": c, "currency": cu, "amount": 100}
        for i, (c, cu) in enumerate([("GB", "GBP"), ("GB", "USD"), ("GB", "GBP"), ("GB", "USD"), ("FR", "EUR"), ("GB", "EUR")])]
print(route_payouts(tree, {}, pays))
# ['barclays', 'hsbc', 'hsbc', 'barclays', None, None]   separate routes, unknown country, unknown currency
us = [{"id": 1, "country": "US", "currency": "USD", "amount": 1}] * 3
print(route_payouts({"US": {"USD": ["zeta", "alpha"]}}, {}, us))
# ['zeta', 'alpha', 'zeta']   ties by routing order, not name
print(route_payouts({"US": {"USD": ["chase", "citi"]}}, {"chase": False, "citi": False},
      [{"id": 1, "country": "US", "currency": "USD", "amount": 1}]))
# [None]   everyone down
```

### Reference
```python
def route_payouts(routing_tree, availability, payouts):
    counts = {}  # (country, currency) -> {partner: payouts sent on that route}
    results = []
    for payout in payouts:
        route = (payout["country"], payout["currency"])
        partners = routing_tree.get(payout["country"], {}).get(payout["currency"], [])
        eligible = [p for p in partners if availability.get(p, True)]
        if not eligible:
            results.append(None)  # unknown route or everyone down: count nothing
            continue
        route_counts = counts.setdefault(route, {})
        # min() returns the FIRST lowest, so ties go by routing order
        best = min(eligible, key=lambda p: route_counts.get(p, 0))
        route_counts[best] = route_counts.get(best, 0) + 1
        results.append(best)
    return results
```
**Why:** `.get` on both levels handles both kinds of unknown route. `min` with a key scans in list order and keeps
the first lowest, which is the tie rule. Each payout does a little work over a short partner list, so 10,000
payouts is fast.

---

## Part 2: weighted traffic splitting

### Read and clarify
- a new 4th argument, `split_config`, shaped like the tree: country → currency → {partner: target %}
- routes **without** a split are routed exactly as in Part 1
- for a split route, for each eligible candidate:
  - **simulate** giving it the payout (its count + 1)
  - `total` = the route's payouts so far, **including this one**
  - deviation = the sum over **all configured partners** of |100 × count / total − target|
  - pick the smallest deviation. On a tie, routing order
- a down partner **keeps its target**: it still counts in the deviation, it just can't be picked
- the spec warns about float rounding: use a 1e-9 tolerance, or compute exactly

**Say:** "That warning matters. I'll compare exact integers instead of floats. `total` is the same for every
candidate, so I can multiply the whole deviation by `total`:

    sum of |100·count − target·total|

That's all integers and ranks the candidates the same way, with no tolerance needed."

### Design (say it)
"Same loop. After finding the eligible partners, look up the route's split. If there's none, use Part 1's `min` by
count. If there is one, use `min` with a `deviation(candidate)` key that simulates the +1 for that candidate.
`split_config` defaults to None, so the Part 1 calls still work."

### Prompt
> Add a 4th parameter `split_config=None` (country → currency → {partner: target percent}). Keep everything else. In
> the loop, get `split = (split_config or {}).get(country, {}).get(currency)`. If there's no split, pick exactly as
> before. If there is:
> - `total = sum of this route's counts + 1`
> - define `deviation(candidate)` as the sum over every partner in `split` of
>   `abs(100 * count - target * total)`, where count is the partner's route count plus 1 if it's the candidate
> - pick `min(eligible, key=deviation)`
>
> Use integers only, no floats or division. Count the pick as before.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `100 * count / total - target` (floats) with no tolerance | Equal deviations come out slightly different, so ties break wrong. Checked: this fails 3 tests (60/30/10, 20/30/50, down partner keeps its target) | "Compare exactly: multiply through by total." |
| The deviation sums only over **eligible** partners | A down partner's target should still count | "The sum is over everyone in the split config." |
| Down partner's % spread over the others | The spec says not to | "It keeps its target. It just can't be picked." |
| `total` without the +1 | The spec says including this payout | "Total includes the simulated payout." |
| Split routes stop using Part 1 for unsplit routes, or `split_config` has no default | Breaks Part 1 behaviour or Part 1 calls | "Unsplit routes are unchanged." |
| Actually adding to the count while simulating | Changes state for candidates that aren't picked | "Simulate: the +1 is only inside the calculation." |

### Your tests
```python
gb = {"GB": {"GBP": ["barclays", "hsbc"]}}
ten = [{"id": i, "country": "GB", "currency": "GBP", "amount": 1000} for i in range(10)]
print(route_payouts(gb, {}, ten, {"GB": {"GBP": {"barclays": 70, "hsbc": 30}}}))
# barclays, hsbc, barclays, barclays, barclays, hsbc, barclays, barclays, hsbc, barclays   (7/3; po_5 is a tie -> barclays)
print(route_payouts(gb, {}, ten[:4], {}))
# ['barclays', 'hsbc', 'barclays', 'hsbc']   empty split_config = Part 1
```

### Reference
```python
def route_payouts(routing_tree, availability, payouts, split_config=None):
    counts = {}  # (country, currency) -> {partner: payouts sent on that route}
    results = []
    for payout in payouts:
        country, currency = payout["country"], payout["currency"]
        route = (country, currency)
        partners = routing_tree.get(country, {}).get(currency, [])
        eligible = [p for p in partners if availability.get(p, True)]
        if not eligible:
            results.append(None)
            continue
        route_counts = counts.setdefault(route, {})
        split = (split_config or {}).get(country, {}).get(currency)
        if split:
            total = sum(route_counts.values()) + 1  # including this payout

            def deviation(candidate):
                # sum of |100*count/total - target|, times total, so it stays an exact integer
                dev = 0
                for partner, target in split.items():
                    count = route_counts.get(partner, 0) + (1 if partner == candidate else 0)
                    dev += abs(100 * count - target * total)
                return dev

            best = min(eligible, key=deviation)
        else:
            best = min(eligible, key=lambda p: route_counts.get(p, 0))
        route_counts[best] = route_counts.get(best, 0) + 1
        results.append(best)
    return results
```

---

## Part 3: negative payout amounts

### Read and clarify
- amounts can be negative (reversals) or zero
- **split routes** now balance **net volume** (the sum of amounts) instead of counts:
  - simulate: the candidate's volume + this payout's amount
  - `total` = the sum of the route's volumes after the simulation. It's the same for every candidate, and **can be 0 or negative**
  - target volume = target / 100 × total. Deviation = the sum over configured partners of |volume − target volume|
- compare **exactly**: amounts can reach millions, so a 1e-9 tolerance isn't safe. "100 × deviation is always an integer"
- when the total is 0, percentage shares would divide by zero, and the router must keep working
- **unsplit** routes still balance by **count**, whatever the amounts

**Say:** "The spec gives me the exact form: 100 × deviation is the sum of |100·volume − target·total|. That's
integers, and there's no division, so a total of 0 is fine."

### Design (say it)
"Split routes get their own `volumes` dict next to `counts`, and the deviation uses volumes plus the amount instead of
counts plus one. Unsplit routes stay on counts. It's the same `min` with a deviation key."

### Prompt
> Keep the structure. Add `volumes`: `(country, currency)` → {partner: net amount}. For split routes, use volumes
> instead of counts:
> - `total = sum of the route's volumes + amount`
> - `deviation(candidate)` = sum over the split's partners of `abs(100 * volume - target * total)`, where volume is
>   the partner's volume plus `amount` if it's the candidate
> - pick with min, then add `amount` to the chosen partner's volume
>
> Unsplit routes keep using counts exactly as before. Integers only, no division.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `/ total` anywhere | `ZeroDivisionError` when the total is 0. Checked: the float-share version crashes on "total of zero" and "zero amounts", and also fails the 10,000-payout case | "No division. Use the integer form the spec gives." |
| `if total == 0: ...` as a special case | Patching a symptom. The integer form needs no special case | "With target volumes the total-0 case just works." |
| Split routes still use counts | They must balance amounts now | "Split routes balance net volume." |
| Unsplit routes switched to volumes | The spec says they still go by count | "Only split routes change." |
| `abs(amount)` | A reversal should **reduce** volume | "Negative amounts subtract." |

### Your tests
```python
gb = {"GB": {"GBP": ["barclays", "hsbc"]}}
split = {"GB": {"GBP": {"barclays": 30, "hsbc": 70}}}
pays = [{"id": i, "country": "GB", "currency": "GBP", "amount": a} for i, a in enumerate([1000, 500, -1500, 400])]
print(route_payouts(gb, {}, pays, split))
# ['hsbc', 'barclays', 'hsbc', 'hsbc']   po_3 makes the total 0 and must not crash
```

### Reference: the final function (passes all 28 tests)
```python
def route_payouts(routing_tree, availability, payouts, split_config=None):
    counts = {}   # (country, currency) -> {partner: payouts sent}   (unsplit routes)
    volumes = {}  # (country, currency) -> {partner: net amount sent} (split routes)
    results = []
    for payout in payouts:
        country, currency, amount = payout["country"], payout["currency"], payout["amount"]
        route = (country, currency)
        partners = routing_tree.get(country, {}).get(currency, [])
        eligible = [p for p in partners if availability.get(p, True)]
        if not eligible:
            results.append(None)
            continue
        split = (split_config or {}).get(country, {}).get(currency)
        if split:
            route_volumes = volumes.setdefault(route, {})
            total = sum(route_volumes.values()) + amount  # same whichever partner gets it

            def deviation(candidate):
                # 100 * sum of |volume - target/100 * total|: exact integers, works when total is 0
                dev = 0
                for partner, target in split.items():
                    volume = route_volumes.get(partner, 0) + (amount if partner == candidate else 0)
                    dev += abs(100 * volume - target * total)
                return dev

            best = min(eligible, key=deviation)
            route_volumes[best] = route_volumes.get(best, 0) + amount
        else:
            route_counts = counts.setdefault(route, {})
            best = min(eligible, key=lambda p: route_counts.get(p, 0))
            route_counts[best] = route_counts.get(best, 0) + 1
        results.append(best)
    return results
```

## Spoken summary (end of the round)
"One loop over the payouts, with per-route state keyed by (country, currency). Part 1 picks the eligible partner with
the fewest payouts, and `min` keeps routing order on ties. For the weighted split, I simulated each candidate and
compared deviations as exact integers by multiplying through by the total, which avoided the float-tie problem the spec
warned about. For negative amounts, split routes track net volume, and the integer form of the deviation has no
division, so a total of zero just works. Unsplit routes never changed."
