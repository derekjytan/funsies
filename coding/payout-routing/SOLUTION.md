# Payout Routing: how to run this round with an AI agent

**Setting:** HackerRank, a blank editor, and an AI agent writes the code (see [../README.md](../README.md) for the
rubric). Each part below covers only **that part**, the way you'd see it in the interview:

1. **Read and clarify:** confirm you understand the problem (in your words, plus an example by hand), then the rules, and a table of clarifying questions (why each matters, and the answer).
2. **Design block:** a plain-English design inside `""" """` at the top of the file, typed while you talk it through. It's your plan,
   with short examples. Then you run it past the agent (no code yet) and decide what to take. It becomes the agent's spec.
3. **Skeleton:** under the design, type the empty functions yourself (`def ...:` with `pass`). It's a few lines,
   and it fixes the names and signatures so the agent only fills in the bodies.
4. **Prompt:** one line telling the agent to fill in the skeleton by following your design.
5. **Check the agent's output:** the mistakes to catch, and what to say.
6. **Test:** your own cases, with the expected output next to each.
7. **Reference code:** passes the tests, so you can judge the agent's version against it.

> Practise in order. Only scroll to the next part once the current one passes `python3 run_tests.py N`.

---

## Part 1: route payouts evenly

### 1. Read and clarify (no agent yet)
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "For each payout in order, I find its route, which is its country and currency, and keep only the partners that are up. I give the payout to the one with the fewest payouts on that route so far, with ties going to whoever is first in the route's list, and add one to their count. If the route doesn't exist or everyone's down, the result is None."
- **Example by hand:** The spec's Sample 1: US/USD is [chase, wells_fargo, citi], and wells_fargo is down. Eligible: chase and citi. 1st payout: both 0, tie, so chase (first in the list). 2nd: citi has fewer, so citi. 3rd: tie again, so chase. Result: chase, citi, chase.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- counts are **per route**: a partner's GB/GBP payouts don't count on GB/USD
- ties go by **routing order**, not by name
- a partner missing from `availability` is **up**. Only `False` means down
- an unknown route can be an unknown country (`FR`), or a known country with an unknown currency (`GB/EUR`). Both give `None`
- a `None` payout changes no counts
- up to 10^4 payouts

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "One result per payout, in the same order?" | The return shape | Yes, a partner name or None for each |
| "Are counts per route, or across all routes?" | Decides the data structure | Per route (country + currency) |
| "On a tie, routing order or alphabetical?" | Changes the tie-breaker | Routing order |
| "A partner missing from availability: up or down?" | Changes the default | Up |
| "Does the amount matter here?" | Whether to balance counts or money | No, counts only |
| "If a payout can't be routed, does it still count for anyone?" | Whether to update counts first | No, None and nothing counted |
| "Is availability fixed for the whole run?" | Whether it can change between payouts | Yes |
| "How many payouts?" | Whether a simple scan is fast enough | Up to 10^4, so scanning a few partners per payout is fine |

### 2. Design block (type this at the top of the file, and talk through it)
```python
"""
APPROACH
One function: route_payouts(routing_tree, availability, payouts)
Returns one partner name (or None) per payout, in the same order.

Keep a count of payouts per partner, separately for each route (country + currency),
so a partner's GB/GBP payouts don't count towards GB/USD.

For each payout:
  1. Look up the partner list for its country, then its currency.
     If either is missing, the list is empty.
  2. Keep only the partners that are up. A partner not in availability counts as up.
  3. If nobody is left, the result is None. Don't count anything.
  4. Otherwise pick the partner with the fewest payouts on this route.
     On a tie, pick the one that comes first in the route's list.
  5. Add one to that partner's count on this route.

Example: GB/GBP is [barclays, hsbc], GB/USD is [hsbc, barclays], everyone up
  GB/GBP  both 0, tie                 -> barclays (first in the GBP list)
  GB/USD  its own counts, both 0      -> hsbc     (first in the USD list)
  GB/GBP  barclays 1, hsbc 0          -> hsbc
  FR/EUR  no such country             -> None
  GB/EUR  GB exists, EUR doesn't      -> None

Keep it small: one function, no classes.
"""
```
**Say:** "All the state is the per-route counts. If I scan the partners in routing order and keep the first lowest,
the tie rule comes for free, so there's no sorting."

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| Round robin with a pointer, or `itertools.cycle` | "It drifts when a partner is down. Fewest-count is what the spec says." Reject |
| A heap per route | "A route has a few partners and there are 10^4 payouts. A scan is fine." Reject |
| A `Router` class | "One function is enough." Reject |
| "What if a currency exists in one country but not another?" | Accept: that's the GB/EUR case. Point to step 1 and add a test |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton (type it yourself, under the design)
```python
def route_payouts(routing_tree, availability, payouts):
    pass
```
**Say:** "That's the exact signature from the problem. The editor is blank, so I'm pinning it down before the agent
starts."

### 4. Prompt
> Fill in `route_payouts` by following the design above exactly. Keep the signature. One function, nothing extra.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `counts[partner]` with no route key | Counts are shared across routes | "Counts are per route, keyed by (country, currency)." |
| `sorted(eligible)` or `key=(count, name)` | Ties broken alphabetically | "Ties go by routing order. Plain `min` over the list does that." |
| `availability[p]` | KeyError for a partner that isn't listed | "Missing means available: `.get(p, True)`." |
| `if availability.get(p):` | A missing partner counts as down | "Default to True." |
| `routing_tree[country][currency]` | KeyError for FR, or for GB/EUR | "`.get` on both levels." |
| Counting before the None check | Unroutable payouts change the counts | "Only count when a partner is picked." |
| A Router class, a heap, `itertools.cycle` | Not in the plan. Round-robin also breaks when a partner is down | "A count dict plus `min`, as in the design." |

### 6. Test (put this under the code)
```python
tree = {"GB": {"GBP": ["barclays", "hsbc"], "USD": ["hsbc", "barclays"]}}
pays = [{"id": i, "country": c, "currency": cu, "amount": 100}
        for i, (c, cu) in enumerate([("GB", "GBP"), ("GB", "USD"), ("GB", "GBP"), ("GB", "USD"), ("FR", "EUR"), ("GB", "EUR")])]
print(route_payouts(tree, {}, pays))
# ['barclays', 'hsbc', 'hsbc', 'barclays', None, None]   separate routes, unknown country, unknown currency
us = [{"id": 1, "country": "US", "currency": "USD", "amount": 1}] * 3
print(route_payouts({"US": {"USD": ["zeta", "alpha"]}}, {}, us))
# ['zeta', 'alpha', 'zeta']   ties by routing order, not name
print(route_payouts({"US": {"USD": ["chase", "citi"]}}, {"chase": False, "citi": False}, us[:1]))
# [None]   everyone down
```

### 7. Reference (11/11)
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

---

## Part 2: weighted traffic splitting

### 1. Read and clarify
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "Some routes now have target percentages. For those, I try giving the payout to each eligible partner, work out how far the route's shares would be from the targets, and pick the closest. Routes without a split work exactly as before."
- **Example by hand:** The spec's Sample 0, split barclays 70 / hsbc 30. 1st payout: barclays gives shares 100/0 (off by 30 + 30 = 60), hsbc gives 0/100 (off by 70 + 70 = 140), so barclays. 2nd: barclays stays 100/0 (60), hsbc makes it 50/50 (20 + 20 = 40), so hsbc.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- a new 4th argument, `split_config`: country → currency → {partner: target %}. It can be empty
- for a split route, for **each eligible candidate**:
  - **simulate** giving it the payout (its count + 1)
  - `total` = the route's payouts so far, **including this one**
  - deviation = the sum over **every configured partner** of |100 × count / total − target|
- smallest deviation wins. On a tie, routing order
- a down partner **keeps its target**: it stays in the sum, it just can't be picked
- the spec warns about float rounding: use a 1e-9 tolerance, or compute exactly

**Say:** "I'd rather compare exactly than use a tolerance. `total` is the same for every candidate, so multiplying the
deviation by `total` doesn't change which one is smallest, and it leaves only integers: the sum of
|100·count − target·total|."

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "Does total include the payout I'm placing?" | Changes every score | Yes |
| "Does a partner that's down keep its target?" | Whether to spread its percentage over the others | Yes, keep it. It just can't be picked |
| "Can I compare exactly instead of with a 1e-9 tolerance?" | Shows you noticed the float problem | Yes, either is allowed |
| "Does split_config always match the routing tree, and add up to 100?" | Whether to validate it | Yes. No validation |
| "Can split_config be empty, or a target be 0?" | Edge cases to test | Both, yes |
| "Do routes without a split behave exactly as before?" | Whether old behaviour must stay | Yes |

### 2. Design block
```python
"""
APPROACH: weighted split
Add an optional 4th argument, split_config, so the old 3-argument calls still work.
The loop stays the same. Only step 4, picking the partner, changes, and only on routes with a split.

Route with no split: pick exactly as before.

Route with a split:
  total = payouts on this route so far, plus this one
  For each partner that's up, pretend it gets this payout, and score it:
    for every partner in the split (including partners that are down):
      add up the gap between 100 x its count and its target x total
  Pick the lowest score. On a tie, the one first in the route's list.
  Then add one to its count, as before.

Why "100 x count" and "target x total": that's the spec's percentage gap multiplied by total.
total is the same for every candidate, so the winner doesn't change, and it's whole numbers only,
so two equal scores really are equal (no float rounding).

Example: GB/GBP split barclays 70 / hsbc 30
  1st payout, total 1:  barclays gets it -> gaps 30 + 30 = 60   hsbc gets it -> 70 + 70 = 140   -> barclays
  2nd payout, total 2:  barclays -> 60 + 60 = 120               hsbc -> 40 + 40 = 80            -> hsbc
  5th payout, counts 3/1, total 5:  barclays -> 50 + 50 = 100   hsbc -> 50 + 50 = 100   tie     -> barclays

A partner that's down keeps its target, so it stays in the score. It just can't be picked.
"""
```

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| Floats with a 1e-9 tolerance | Allowed by the spec. Say why you still prefer exact whole numbers: there's no tolerance to get wrong |
| Spread a down partner's target over the others | "The spec says it keeps its target." Reject |
| Save the +1 into the counts while trying each partner | "Only the winner gets counted." Reject |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton
No new functions. Only the signature changes, so edit that line yourself:
```python
def route_payouts(routing_tree, availability, payouts, split_config=None):
    ...  # the Part 1 body stays
```
**Say:** "`split_config` defaults to None so the old three-argument calls still work."

### 4. Prompt
> Change the "pick a partner" step in `route_payouts` as the new design describe. Keep everything else the same.
> Integers only, no division.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `100 * count / total - target` with no tolerance | Equal deviations come out slightly different, so ties break wrong (checked: fails 3 of this part's tests) | "Compare exactly: multiply through by total." |
| The sum only covers **eligible** partners | A down partner's target must still count | "The sum is over everyone in the split config." |
| A down partner's % spread over the others | The spec says not to | "It keeps its target." |
| `total` without the +1 | The spec says including this payout | "Total includes the simulated payout." |
| Writing the +1 into `counts` while simulating | Changes state for candidates that aren't picked | "Simulate inside the calculation only." |
| No default for `split_config`, or unsplit routes changed | Breaks the earlier behaviour | "Unsplit routes are unchanged." |

### 6. Test
```python
gb = {"GB": {"GBP": ["barclays", "hsbc"]}}
ten = [{"id": i, "country": "GB", "currency": "GBP", "amount": 1000} for i in range(10)]
print(route_payouts(gb, {}, ten, {"GB": {"GBP": {"barclays": 70, "hsbc": 30}}}))
# barclays, hsbc, barclays, barclays, barclays, hsbc, barclays, barclays, hsbc, barclays   (7/3; po_5 is the tie)
print(route_payouts(gb, {}, ten[:4], {}))
# ['barclays', 'hsbc', 'barclays', 'hsbc']   empty split_config = the old behaviour
```

### 7. Reference (20/20 for Parts 1–2)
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

### 1. Read and clarify
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "Amounts can now be negative or zero. Split routes balance net money instead of payout counts. Routes without a split still balance by count."
- **Example by hand:** The spec's Sample 1, 3rd payout: barclays 500, hsbc 1000, amount -1500, split 30/70. Total = 0, so both targets are 0. Giving it to barclays leaves -1000 / 1000 (off by 2000). Giving it to hsbc leaves 500 / -500 (off by 1000). So hsbc, and nothing divides by zero.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- a partner's net volume on a route = the sum of the amounts it was sent there. Negative amounts reduce it
- for each eligible candidate: simulate its volume + this amount
- `total` = the sum of the route's volumes after that. It's the same for every candidate, and **can be 0 or negative**
- target volume = target / 100 × total. Deviation = the sum over configured partners of |volume − target volume|
- compare **exactly**: amounts can reach millions, so a fixed 1e-9 tolerance isn't safe. "100 × deviation is always an integer"
- a total of 0 must still work (percentage shares would divide by zero)
- unsplit routes: by count, whatever the amounts

**Say:** "The spec gives me the exact form: 100 × deviation is the sum of |100·volume − target·total|. That's integers
with no division, so a total of zero isn't a special case."

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "The total can be 0 or negative. What should happen then?" | Percentages would divide by zero | Keep working. The whole-number form has no division |
| "Do routes without a split care about amounts now?" | Whether to change them | No, still by count |
| "Is a zero-amount payout still routed and counted?" | Edge case | Yes. Unsplit: +1 count. Split: +0 volume |
| "Exact comparison, or is a tolerance fine?" | Amounts reach millions | Exact. 100 × deviation is always a whole number |

### 2. Design block
```python
"""
APPROACH: net volume on split routes
Routes with a split now balance money instead of payout counts.
Routes without a split don't change: still by count.

Also keep a net volume per partner, separately for each route: the sum of the amounts it was sent.
A negative amount lowers it.

Route with a split:
  total = the route's volume so far, plus this amount (the same whoever gets it; can be 0 or negative)
  For each partner that's up, pretend it gets this amount, and score it:
    for every partner in the split:
      add up the gap between 100 x its volume and its target x total
  Pick the lowest score (ties by routing order), then add the amount to its volume.

Why this form: it's the spec's "100 x deviation", which is always a whole number.
There's no dividing, so a total of 0 is just a normal case.

Example: split barclays 30 / hsbc 70, volumes so far barclays 500 / hsbc 1000, next amount -1500
  total = 1500 - 1500 = 0, so both targets are 0
  barclays gets it -> -1000 and 1000 -> gaps 100000 + 100000 = 200000
  hsbc gets it     ->   500 and -500 -> gaps  50000 +  50000 = 100000   -> hsbc
"""
```

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| A special case for `total == 0` | "The whole-number form handles 0 already." Reject |
| `abs(amount)` | "A reversal must lower the volume." Reject |
| Switch unsplit routes to volume too | "The spec says they stay by count." Reject |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton
Nothing to add. The signature is the same as before, and the change is inside the split branch.
**Say:** "No new functions or arguments. Only the split branch changes, from counts to volumes."

### 4. Prompt
> Change only the split-route branch of `route_payouts` as the new design describe. Unsplit routes keep using
> counts. Integers only, no division.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `/ total` anywhere | `ZeroDivisionError` when the total is 0 (checked: a share-based version crashes on this part's tests) | "No division. Use the integer form the spec gives." |
| `if total == 0:` as a special case | Patches a symptom. The integer form needs no special case | "With target volumes, zero just works." |
| Split routes still use counts | They must balance amounts now | "Split routes use net volume." |
| Unsplit routes switched to volumes | The spec says they still go by count | "Only split routes change." |
| `abs(amount)` | A reversal must **reduce** volume | "Negative amounts subtract." |

### 6. Test
```python
gb = {"GB": {"GBP": ["barclays", "hsbc"]}}
split = {"GB": {"GBP": {"barclays": 30, "hsbc": 70}}}
pays = [{"id": i, "country": "GB", "currency": "GBP", "amount": a} for i, a in enumerate([1000, 500, -1500, 400])]
print(route_payouts(gb, {}, pays, split))
# ['hsbc', 'barclays', 'hsbc', 'hsbc']   the third payout makes the total 0 and must not crash
```

### 7. Reference (28/28 for Parts 1–3)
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
