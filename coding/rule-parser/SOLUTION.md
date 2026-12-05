# Rule Parser: how to run this round with an AI agent

**Setting:** HackerRank, blank editor, an AI agent writes the code (see [../README.md](../README.md) for the loop and
the rubric). This guide gives, for each part:
- what to clarify
- the design to say out loud
- a prompt to give the agent
- **what to check in its output** (where agents usually go wrong)
- your own tests
- reference code to judge the agent's output against

The reference code passes every test: Part 1 10/10, Part 2 22/22, Part 3 27/27, Part 4 35/35.

> Practise in order. Don't read Part N+1 here until Part N passes.

---

## Part 1: flag rules

### Read and clarify (no agent yet)
**Say back:** "Rules are checked in order. The first rule whose condition is true decides ACCEPT or BLOCK, and if
none match it's ACCEPT. In Part 1 a condition is just a field name, true if the field is there and truthy."

Rules list (write it down, you'll test each one):
- first match wins, in the order rules were added
- no match → `"ACCEPT"`
- missing field → false. "Truthy" means `0`, `""` and `None` are false, and `"false"` (a non-empty string) is **true**
- keywords (`BLOCK`, `if`) are case-insensitive. Field names are case-sensitive
- input is well-formed, so no validation is needed

**Ask the interviewer:** "Can there be extra spaces in a rule?" (Yes, there's a test for it.) "Can a field name
contain the word `if`?" (Yes: `verified_identifier`.)

### Design (say it before prompting)
"`add_rule` splits each rule once into an action and a condition, and stores them in a list. `evaluate` walks the
list and returns the first action whose condition is true. I'm keeping the condition as its own string, because the
README's keyword list already mentions AND, OR, NOT and IN, so conditions will get more complex later."

### Prompt
> Write a Python class `RuleProcessor` with `add_rule(rule)`, `evaluate(transaction)` and `process(transactions)`.
> A rule looks like `BLOCK if fraud_flag`. In `add_rule`, strip the rule and split it on whitespace **at most twice**
> into action, the `if` keyword, and condition. Store `(action.upper(), condition)` in a list. `evaluate` goes through
> the rules in order and returns the action of the first rule where `transaction.get(condition)` is truthy, otherwise
> `"ACCEPT"`. `process` returns `[evaluate(t) for t in transactions]`. Only this: no regex, no extra classes, no
> validation, and nothing for comparisons or AND/OR yet.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `rule.split(" if ")` | Breaks on `IF`, on extra spaces, and on a field like `verified_identifier` | "Split on whitespace at most twice, then ignore the middle word." |
| `rule.split()` with no limit | Works now, but Part 2 conditions have spaces, so it'll break | "Use maxsplit 2 so the condition stays in one piece." |
| `condition in transaction` | Ignores truthiness: `{"fraud_flag": False}` would BLOCK | "Present **and** truthy, so use `.get()`." |
| `== True` | `1` and `"yes"` should count as true | "Truthy, not equal to True." |
| `.lower()` on the condition | Field names are case-sensitive | "Only the keywords are case-insensitive." |
| No `.strip()` | `'  BLOCK   if   fraud_flag  '` leaves `'fraud_flag  '` as the field | (fix it yourself: add `.strip()`) |
| A `Rule` class, an enum, a parser class | Over-engineering for Part 1 | "Keep it as a list of tuples for now." |

### Your tests (write them before running)
```python
p = RuleProcessor()
p.add_rule("BLOCK if fraud_flag")
p.add_rule("accept IF trusted_partner")
print(p.evaluate({"fraud_flag": True, "trusted_partner": True}))  # BLOCK  (first match wins)
print(p.evaluate({"trusted_partner": True}))                      # ACCEPT (rule 2, keywords in any case)
print(p.evaluate({"fraud_flag": 0}))                              # ACCEPT (falsy)
print(p.evaluate({"amount": 20}))                                 # ACCEPT (nothing matches)
q = RuleProcessor()
q.add_rule("  BLOCK   if   verified_identifier  ")
print(q.evaluate({"verified_identifier": "yes"}))                 # BLOCK  (spaces, 'if' inside the name)
```

### Reference
```python
class RuleProcessor:
    def __init__(self):
        self.rules = []  # list of (action, condition), in the order added

    def add_rule(self, rule):
        action, _, condition = rule.strip().split(None, 2)
        self.rules.append((action.upper(), condition))

    def evaluate(self, transaction):
        for action, condition in self.rules:
            if transaction.get(condition):
                return action  # first matching rule wins
        return "ACCEPT"

    def process(self, transactions):
        return [self.evaluate(t) for t in transactions]
```
**A real failure from practice:** the first version had no `.strip()`, and "extra whitespace around tokens" failed
(`got ['ACCEPT'], want ['BLOCK']`). `split(None, 2)` stops after two splits, so the last piece keeps its trailing spaces.
**Say:** "The condition still has trailing spaces. That's a one-word fix, so I'll add `.strip()` myself."

---

## Part 2: comparisons and AND / OR

### Read and clarify
New rules list:
- operators `=  !=  >  <  >=  <=` (note: `=`, not `==`)
- literals are numbers (`10000`, `99.5`) or **single-quoted** strings
- for `=` and `!=`, the literal can be on **either side**: `'RU' = country`
- AND / OR are evaluated **strictly left to right, with no precedence**: `a OR b AND c` = `(a OR b) AND c`
- string literals can contain spaces and keywords: `'Black and Decker'` is one value
- flag conditions still work and can be mixed in

**Ask the interviewer:**
- "A comparison on a missing field is false. Does that include `!=`?" (Yes: `country != 'US'` with no country is false.)
- "What if the types don't match, like `'big' > 10000`?" (False, and no crash.)

**Say:** "The left-to-right rule is unusual. Most languages do AND before OR, so I'll make sure the agent doesn't
use normal precedence or Python's `eval`."

### Design (say it)
"Two steps. A **tokenizer** turns the condition into tokens, keeping a quoted string as one token with its quotes,
so I know it's a string literal. Then an **evaluator** reads one condition (a flag, or `left op right`), then
repeatedly reads an AND/OR and the next condition, and combines them into a running result. That running result is
exactly what left to right means. `add_rule` stores the tokens instead of the raw string."

### Prompts (two small ones, not one big one)
> **1.** Write `tokenize(text)` returning a list of string tokens. Walk the string with an index. Skip whitespace.
> A `'` starts a string literal: take everything up to the next `'` as one token, **including the quotes**.
> `= ! < >` start an operator: take one character, plus a following `=` if there is one. Anything else is a word:
> read until whitespace, a quote or an operator character. No regex.

Check it before going on: `tokenize("merchant = 'Black and Decker' OR amount>=99.5")` should give
`['merchant', '=', "'Black and Decker'", 'OR', 'amount', '>=', '99.5']`.

> **2.** Change `add_rule` to store `tokenize(condition)`. Write `evaluate_tokens(tokens, transaction)`: read one
> condition, then while tokens remain, read an AND/OR (case-insensitive) and the next condition, and combine with the
> running result. **No operator precedence, strictly left to right. Don't use eval.** A condition is
> `left op right` if the next token is an operator, otherwise a flag (`bool(transaction.get(token))`). For a
> comparison, turn each side into a value: a quoted token is the string without the quotes, a number is `float()`, and
> anything else is a field lookup. If either side is a missing field, the comparison is False. If comparing raises
> TypeError, it's False.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `eval(...)`, or rewriting into a Python expression | Python uses AND-before-OR precedence, and it's unsafe | "No eval. Left to right with a running result." |
| Split on OR first, then AND (or a precedence parser) | Gives precedence the spec says not to use | "The spec says `a OR b AND c` means `(a OR b) AND c`." |
| `condition.split()` to tokenize | Breaks `'Black and Decker'` into three tokens, and `and` is read as a keyword | "Strings with spaces must be one token." |
| Only handles the field on the left | `'RU' = country` fails | "The literal can be on either side. Resolve both sides the same way." |
| `transaction.get(field) != value` | A missing field gives `None != 'US'`, which is **True**, but it should be false | "A missing field makes the comparison false, even for `!=`." |
| `int(token)` | Crashes on `99.5` | "Use `float`." |
| No `try` around `>` | `'big' > 10000` raises TypeError | "A type mismatch is false, not a crash." |
| `==` in the operator list but no `=` | The spec uses a single `=` | "The operator is `=`." |
| A token class, an AST, a Parser class | More than needed | "Tokens can be plain strings, and the evaluator can be one function." |

### Your tests
```python
p = RuleProcessor()
p.add_rule("BLOCK if trusted_partner OR fraud_flag AND amount > 100")
print(p.evaluate({"trusted_partner": True, "amount": 50}))   # ACCEPT: (T OR F) AND F. Normal precedence would say BLOCK
q = RuleProcessor()
q.add_rule("BLOCK if merchant = 'Black and Decker'")
q.add_rule("BLOCK if 'RU' = country")
q.add_rule("BLOCK if country != 'US'")
print(q.evaluate({"merchant": "Black and Decker"}))         # BLOCK (one string token)
print(q.evaluate({"country": "RU"}))                        # BLOCK (literal on the left)
print(q.evaluate({}))                                       # ACCEPT (missing field: != is false too)
r = RuleProcessor()
r.add_rule("BLOCK if amount >= 99.5")
print(r.evaluate({"amount": 99.5}), r.evaluate({"amount": "big"}))  # BLOCK ACCEPT
```

### Reference
```python
OPS = ("=", "!=", ">", "<", ">=", "<=")


class RuleProcessor:
    def __init__(self):
        self.rules = []  # list of (action, tokens), in the order added

    def add_rule(self, rule):
        action, _, condition = rule.strip().split(None, 2)
        self.rules.append((action.upper(), tokenize(condition)))

    def evaluate(self, transaction):
        for action, tokens in self.rules:
            if evaluate_tokens(tokens, transaction):
                return action
        return "ACCEPT"

    def process(self, transactions):
        return [self.evaluate(t) for t in transactions]


def tokenize(text):
    tokens = []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text[i] == "'":
            end = text.index("'", i + 1)
            tokens.append(text[i:end + 1])  # keep the quotes so we know it's a string
            i = end + 1
        elif text[i] in "=!<>":
            end = i + 1
            if end < len(text) and text[end] == "=":  # >=, <=, !=
                end += 1
            tokens.append(text[i:end])
            i = end
        else:
            end = i
            while end < len(text) and not text[end].isspace() and text[end] not in "=!<>'":
                end += 1
            tokens.append(text[i:end])
            i = end
    return tokens


def evaluate_tokens(tokens, transaction):
    result, i = condition(tokens, 0, transaction)
    while i < len(tokens):
        op = tokens[i].upper()
        right, i = condition(tokens, i + 1, transaction)
        if op == "AND":
            result = result and right
        else:
            result = result or right
    return result


def condition(tokens, i, transaction):
    # one flag or one comparison starting at tokens[i]. returns (True/False, next index)
    if i + 1 < len(tokens) and tokens[i + 1] in OPS:
        return compare(tokens[i], tokens[i + 1], tokens[i + 2], transaction), i + 3
    return bool(transaction.get(tokens[i])), i + 1


def value(token, transaction):
    if token.startswith("'"):
        return token[1:-1]
    try:
        return float(token)
    except ValueError:
        return transaction.get(token)  # a field name. None if missing


def compare(left, op, right, transaction):
    a = value(left, transaction)
    b = value(right, transaction)
    if a is None or b is None:
        return False
    try:
        if op == "=":
            return a == b
        if op == "!=":
            return a != b
        if op == ">":
            return a > b
        if op == "<":
            return a < b
        if op == ">=":
            return a >= b
        return a <= b
    except TypeError:  # e.g. "big" > 10000
        return False
```
**Why each piece:**
- **Keep the quotes on string tokens:** `'10000'` (a string) and `10000` (a number) mean different things, and the
  quotes are how `value()` tells them apart. It's also why `'Sand OR Sea'` is never read as the keyword OR.
- **`condition` returns `(result, next index)`:** a flag uses 1 token and a comparison uses 3, so the caller needs to
  know where to continue. Part 3 builds on this shape.
- **The running `result`:** combining each new condition with everything so far is exactly "left to right, no precedence".
- **`value()` treats both sides the same way:** so `'RU' = country` works with no special case.
- **`a is None or b is None` → False:** this is the missing-field rule, and it covers `!=` too.

**Debugging tip:** when a rule fails, `print(tokenize(condition))` first. Most Part 2 bugs are bad tokens.

---

## Part 3: parentheses

### Read and clarify
- parentheses group conditions, nested to any depth
- outside parentheses, Part 2's left-to-right rule still applies
- parentheses **inside a string literal** are just characters: `'Toys (R) Us'`

**Say:** "A parenthesised group acts like one condition. So my `condition` function can handle it by evaluating the
inside as a whole expression, which is recursion. The tokenizer already treats quoted strings as one token, so
parentheses inside quotes are safe for free."

### Design (say it)
"Three small changes, and nothing else moves:
1. The tokenizer makes `(` and `)` their own tokens.
2. The left-to-right loop becomes `expression(tokens, i)`, which stops at `)` or at the end, and returns
   `(result, next index)`.
3. `condition` sees `(`, calls `expression` on what follows, and skips the `)`."

### Prompt
> Keep everything from Part 2. Three changes only:
> 1. In `tokenize`, make `(` and `)` single-character tokens, and stop words at them.
> 2. Rename the loop to `expression(tokens, i, transaction)`. It loops while `i < len(tokens) and tokens[i] != ")"`,
>    and returns `(result, i)`. `evaluate_tokens` calls `expression(tokens, 0, transaction)` and returns the result.
> 3. At the top of `condition`: if `tokens[i] == "("`, call `expression(tokens, i + 1, transaction)` and return its
>    result with the index plus one, to skip the `)`.
>
> Don't rewrite the rest, and don't add a parser class.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| Regex or `str.find(")")` on the raw rule to strip parentheses | Breaks on nesting and on `'Toys (R) Us'` | "Work on tokens, not the raw string. Recursion handles nesting." |
| A full rewrite into an AST or Parser class | Over-engineering, and it risks breaking Part 2 | "Only the three changes I listed." |
| The `)` isn't skipped after a group | The outer loop reads `)` as an operator | "Return the index plus one after the group." |
| AND binds tighter inside the group | The no-precedence rule also applies inside parentheses | "Inside the group it's the same left-to-right loop." |

### Your tests
```python
p = RuleProcessor()
p.add_rule("BLOCK if trusted_partner OR (fraud_flag AND amount > 100)")
print(p.evaluate({"fraud_flag": True, "amount": 50}))     # ACCEPT
print(p.evaluate({"trusted_partner": True}))              # BLOCK
q = RuleProcessor()
q.add_rule("BLOCK if country = 'CA' AND (amount > 500 OR (card_type = 'prepaid' AND new_card))")
q.add_rule("BLOCK if (merchant = 'Toys (R) Us')")
print(q.evaluate({"country": "CA", "amount": 50, "card_type": "prepaid", "new_card": True}))  # BLOCK (nested)
print(q.evaluate({"merchant": "Toys (R) Us"}))            # BLOCK (parentheses inside quotes)
```

### Reference (changes from Part 2)
```python
# tokenize: a new branch, and stop words at parentheses
        elif text[i] in "()":
            tokens.append(text[i])
            i += 1
        ...
            while end < len(text) and not text[end].isspace() and text[end] not in "=!<>'()":


def evaluate_tokens(tokens, transaction):
    result, i = expression(tokens, 0, transaction)
    return result


def expression(tokens, i, transaction):
    # conditions joined by AND / OR, left to right, until the end or a ")"
    result, i = condition(tokens, i, transaction)
    while i < len(tokens) and tokens[i] != ")":
        op = tokens[i].upper()
        right, i = condition(tokens, i + 1, transaction)
        if op == "AND":
            result = result and right
        else:
            result = result or right
    return result, i


def condition(tokens, i, transaction):
    if tokens[i] == "(":
        result, i = expression(tokens, i + 1, transaction)
        return result, i + 1  # skip the ")"
    ...  # comparison and flag, as in Part 2
```
**Say:** "Because `condition` returns the next index, a group is just another kind of condition. Nesting works
automatically, because `expression` and `condition` call each other."

---

## Part 4: NOT and IN

### Read and clarify
- `NOT` negates the **single operand** that follows it (a flag, a comparison or a group), and binds tighter than AND/OR
- `NOT verified AND amount > 1000` = `(NOT verified) AND ...`
- `field IN ('a', 'b')` checks membership in a list of literals, which can be strings or numbers. A single item is allowed
- keywords are case-insensitive (`not`, `in`)

**Ask the interviewer:** "`NOT verified` when `verified` is missing: the flag is false, so NOT makes it true?" (Yes.)
"`missing_field IN (...)`?" (False.)

### Design (say it)
"Both are new kinds of **condition**, not new loop logic.
- `NOT`: call `condition` on what follows and negate it. Calling `condition` rather than `expression` is what makes
  it bind tighter than AND/OR.
- `IN`: when the token after a field is `IN`, read the values between the parentheses, skipping commas.
- The tokenizer adds `,` as a token."

### Prompt
> Keep everything. Changes:
> 1. In `tokenize`, add `,` as a single-character token, like the parentheses.
> 2. At the top of `condition`: if the token is `NOT` (case-insensitive), call `condition` (not `expression`) on the
>    next index and return `not` the result.
> 3. Next in `condition`: if the token after this one is `IN` (case-insensitive), look up the field, skip `field IN (`,
>    collect `value(token)` for each token up to `)`, skipping commas, and return whether the field is present and in
>    that list, with the index after the `)`.
>
> The IN check must come before the `(` group check.

### Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| NOT calls `expression` | `NOT verified AND amount > 1000` becomes `NOT (verified AND ...)` | "NOT takes one operand. Call `condition`." |
| The IN list goes through the `(` group branch | It tries to evaluate `'Casino Royale'` as a condition | "Check for IN first, and read the list as values." |
| No `,` in the tokenizer | `'US',` sticks to the comma, or the list parses wrong | "Commas are their own tokens." |
| Values compared with the quotes still on | `'X'` never equals `X` | "Use `value()` so the quotes are removed and numbers are floats." |
| A missing field with IN returns True | It should be false | "Missing field, false." |

### Your tests
```python
p = RuleProcessor()
p.add_rule("BLOCK if NOT verified AND amount > 1000")
print(p.evaluate({"verified": False, "amount": 5000}))   # BLOCK
print(p.evaluate({"verified": False, "amount": 10}))     # ACCEPT (NOT only covers 'verified')
q = RuleProcessor()
q.add_rule("BLOCK if merchant IN ('Casino Royale', 'Crypto and Co')")
q.add_rule("BLOCK if not (country in ('US', 'CA'))")
print(q.evaluate({"merchant": "Crypto and Co", "country": "US"}))  # BLOCK
print(q.evaluate({"country": "US"}))                     # ACCEPT
print(q.evaluate({"country": "MX"}))                     # BLOCK
```

### Reference: the final file (passes all 35 tests)
```python
OPS = ("=", "!=", ">", "<", ">=", "<=")


class RuleProcessor:
    def __init__(self):
        self.rules = []  # list of (action, tokens), in the order added

    def add_rule(self, rule):
        action, _, condition = rule.strip().split(None, 2)
        self.rules.append((action.upper(), tokenize(condition)))

    def evaluate(self, transaction):
        for action, tokens in self.rules:
            if evaluate_tokens(tokens, transaction):
                return action
        return "ACCEPT"

    def process(self, transactions):
        return [self.evaluate(t) for t in transactions]


def tokenize(text):
    tokens = []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text[i] == "'":
            end = text.index("'", i + 1)
            tokens.append(text[i:end + 1])  # keep the quotes so we know it's a string
            i = end + 1
        elif text[i] in "(),":
            tokens.append(text[i])
            i += 1
        elif text[i] in "=!<>":
            end = i + 1
            if end < len(text) and text[end] == "=":  # >=, <=, !=
                end += 1
            tokens.append(text[i:end])
            i = end
        else:
            end = i
            while end < len(text) and not text[end].isspace() and text[end] not in "=!<>'(),":
                end += 1
            tokens.append(text[i:end])
            i = end
    return tokens


def evaluate_tokens(tokens, transaction):
    result, i = expression(tokens, 0, transaction)
    return result


def expression(tokens, i, transaction):
    # conditions joined by AND / OR, left to right, until the end or a ")"
    result, i = condition(tokens, i, transaction)
    while i < len(tokens) and tokens[i] != ")":
        op = tokens[i].upper()
        right, i = condition(tokens, i + 1, transaction)
        if op == "AND":
            result = result and right
        else:
            result = result or right
    return result, i


def condition(tokens, i, transaction):
    # one flag, comparison, IN, NOT or (group) starting at tokens[i]. returns (True/False, next index)
    if tokens[i].upper() == "NOT":
        result, i = condition(tokens, i + 1, transaction)  # NOT takes just the next operand
        return not result, i
    if i + 1 < len(tokens) and tokens[i + 1].upper() == "IN":
        field = transaction.get(tokens[i])
        i += 3  # skip field, IN, "("
        values = []
        while tokens[i] != ")":
            if tokens[i] != ",":
                values.append(value(tokens[i], transaction))
            i += 1
        return field is not None and field in values, i + 1
    if tokens[i] == "(":
        result, i = expression(tokens, i + 1, transaction)
        return result, i + 1  # skip the ")"
    if i + 1 < len(tokens) and tokens[i + 1] in OPS:
        return compare(tokens[i], tokens[i + 1], tokens[i + 2], transaction), i + 3
    return bool(transaction.get(tokens[i])), i + 1


def value(token, transaction):
    if token.startswith("'"):
        return token[1:-1]
    try:
        return float(token)
    except ValueError:
        return transaction.get(token)  # a field name. None if missing


def compare(left, op, right, transaction):
    a = value(left, transaction)
    b = value(right, transaction)
    if a is None or b is None:
        return False
    try:
        if op == "=":
            return a == b
        if op == "!=":
            return a != b
        if op == ">":
            return a > b
        if op == "<":
            return a < b
        if op == ">=":
            return a >= b
        return a <= b
    except TypeError:  # e.g. "big" > 10000
        return False
```

## Spoken summary (end of the round)
"I split each rule into an action and a condition, and check rules in order, first match wins. For Part 2 I had the
agent write a tokenizer that keeps quoted strings whole, and an evaluator that combines conditions left to right with
a running result, because the spec said no precedence. I caught it reaching for normal precedence. Parentheses were
just another kind of condition, using recursion, and NOT and IN were two more kinds. Each part changed one function,
and the rest stayed the same."
