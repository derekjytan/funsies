### 1 Firewall

**Background:**
You are building a lightweight firewall for our payment processing system. You will receive a list of transactions and a list of rules. You need to evaluate each transaction against the rules in order.

**Instructions:**

A Rule consists of an action (ALLOW or BLOCK) and a condition (e.g., amount > 500).

If a transaction meets a rule's condition, apply the action and stop evaluating further rules.

If a transaction matches no rules, the default action is ALLOW.

**Part 1:** Handle simple rules with a single condition using `=`.

**Part 2:** Extend your logic to handle compound conditions using a single AND and OR.

**Part 3:** Extend your logic to handle NESTED compound conditions using potentially multiple AND and ORs. ex (cond1 OR (cond2 and cond3))

**Input example cases up to part 1 and 2.**

```python
raw_rules = [
    "BLOCK IF amount > 1000",
    "BLOCK IF country == 'RU'",
    "ACCEPT IF merchant == 'trusted_partner' AND amount < 500",
    "BLOCK IF merchant == 'crypto' OR merchant == 'casino'"
]
```
