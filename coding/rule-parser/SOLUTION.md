# Rule Parser: how to run this round with an AI agent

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

## Part 1: flag rules

### 1. Read and clarify (no agent yet)
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "Rules are checked in the order they were added. The first rule whose condition is true decides ACCEPT or BLOCK, and if none match it's ACCEPT. A condition is just a field name, true if the field is there and truthy."
- **Example by hand:** Rules `BLOCK if fraud_flag`, then `ACCEPT if trusted_partner`. A transaction with both set gives BLOCK, because rule 1 is checked first and decides. One with neither gives ACCEPT, the default. One with `fraud_flag: 0` also gives ACCEPT, because 0 isn't truthy.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules (you'll test each one):
- first match wins, in insertion order
- no match → `"ACCEPT"`
- a missing field is false. Truthy means `0`, `""`, `None` and `[]` are false, and a non-empty string like `"false"` is **true**
- keywords (`BLOCK`, `if`) are case-insensitive. Field names are case-sensitive
- input is well-formed, so no validation

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "Is the input always well-formed, or should I validate it?" | Decides whether to write any error handling | Well-formed. No validation |
| "Are keywords case-insensitive? And field names?" | Decides what gets upper-cased | Keywords ignore case. Field names don't |
| "Is a flag true only when it's `True`, or for any truthy value like `1` or `'yes'`?" | `== True` vs a truthiness check | Any truthy value. Missing, `0`, `""` and `None` are false |
| "Can rules have extra spaces?" | Decides whether to trim | Assume yes. Trimming is free |
| "Can a field name contain the word `if`, like `verified_identifier`?" | Rules out splitting on the text "if" | Assume yes |
| "Can `add_rule` be called again after evaluating?" | Rules out precomputing anything | Assume yes. The list is read on every evaluate, so it just works |
| "Roughly how many rules and transactions?" | Tells you whether a plain loop is fast enough | Not given. Assume small, and say a loop over the rules is fine |

### 2. Design block (type this at the top of the file, and talk through it)
```python
"""
APPROACH
A rule looks like "<ACTION> if <CONDITION>". For now the condition is one field name.

RuleProcessor keeps a list of rules, each stored as (action, field), in the order they were added.

add_rule(rule):
  Trim the rule and split it into 3 pieces on whitespace: action, "if", field.
  (Split on whitespace, not on the text " if ", so a field like verified_identifier stays whole.)
  Store the action in upper case, because keywords ignore case. Keep the field as written.
  e.g. "  block IF fraud_flag "  ->  stores (BLOCK, fraud_flag)

evaluate(transaction):
  Go through the rules in order. A rule matches when its field is in the transaction
  and its value is truthy. The first match decides: return its action.
  If nothing matches, return ACCEPT.
  e.g. rules: BLOCK if fraud_flag, then ACCEPT if trusted_partner
    fraud_flag true, trusted_partner true  -> rule 1 matches              -> BLOCK
    only trusted_partner true              -> rule 1 missing, rule 2 hits -> ACCEPT
    fraud_flag is 0                        -> 0 is falsy, nothing hits    -> ACCEPT (the default)

process(transactions): evaluate each one, return the list of results.

Keep it small: no regex, no extra classes, no input validation.
"""
```
**Say:** "Each rule is stored as a pair, so evaluating is just a loop that returns on the first match. Looking the
field up with a default of nothing covers both 'missing' and 'falsy' in one check."

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| A regex to parse the rule | "A split on whitespace is enough for one field name." Reject |
| Validating rules and raising errors | "The spec says input is well-formed." Reject |
| "The string `'false'` would count as true" | Check it against the spec: truthy, so yes, that's correct. Add it as a test |
| A `Rule` class or an enum for actions | "A tuple per rule is enough." Reject |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton (type it yourself, under the design)
```python
class RuleProcessor:
    def __init__(self):
        pass

    def add_rule(self, rule):
        pass

    def evaluate(self, transaction):
        pass

    def process(self, transactions):
        pass
```
**Say:** "These are the exact names from the problem. The editor is blank, so I'm pinning them down before the agent
starts."

### 4. Prompt
> Fill in the skeleton by following the design above exactly. Keep the names and signatures. Nothing beyond what
> the design describes.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `rule.split(" if ")` | Breaks on `IF`, on extra spaces, and on `verified_identifier` | "Split on whitespace at most twice, like the design says." |
| `condition in transaction` | Ignores truthiness: `{"fraud_flag": False}` would BLOCK | "Present **and** truthy. Use `.get()`." |
| `== True` | `1` and `"yes"` should count as true | "Truthy, not equal to True." |
| `.lower()` on the condition | Field names are case-sensitive | "Only the keywords are case-insensitive." |
| No `.strip()` | `'  BLOCK   if   fraud_flag  '` leaves `'fraud_flag  '` | Fix it yourself: add `.strip()` |
| A `Rule` class, an enum, input checks | More than the design asked for | "Keep it as a list of tuples." |

### 6. Test (put this under the code)
```python
p = RuleProcessor()
p.add_rule("BLOCK if fraud_flag")
p.add_rule("accept IF trusted_partner")
print(p.evaluate({"fraud_flag": True, "trusted_partner": True}))  # BLOCK  (first match wins)
print(p.evaluate({"trusted_partner": True}))                      # ACCEPT (rule 2, keyword case)
print(p.evaluate({"fraud_flag": 0}))                              # ACCEPT (falsy)
print(p.evaluate({"amount": 20}))                                 # ACCEPT (nothing matches)
q = RuleProcessor()
q.add_rule("  BLOCK   if   verified_identifier  ")
print(q.evaluate({"verified_identifier": "yes"}))                 # BLOCK  (spaces, 'if' inside the name)
```

### 7. Reference (10/10)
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
**A real failure from practice:** without `.strip()`, the "extra whitespace" test fails (`got ['ACCEPT'], want
['BLOCK']`). `split(None, 2)` stops after two splits, so the last piece keeps its trailing spaces.
**Say:** "The condition still has trailing spaces. That's a one-word fix, so I'll add `.strip()` myself."

---

## Part 2: comparisons and AND / OR

### 1. Read and clarify
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "Conditions can now compare a field with a number or a quoted string, and conditions can be joined with AND / OR, evaluated strictly left to right with no precedence. Flags still work."
- **Example by hand:** `BLOCK if trusted_partner OR fraud_flag AND amount > 100`, with `trusted_partner` true and `amount` 50. Left to right: true OR false = true, then true AND (50 > 100 is false) = false. So no match: ACCEPT. Normal precedence would give BLOCK, so this example is worth saying out loud.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- operators `=  !=  >  <  >=  <=` (a single `=`, not `==`)
- literals are numbers (`10000`, `99.5`) or **single-quoted** strings (`'US'`)
- for `=` and `!=`, the literal can be on **either side**: `'RU' = country`
- `a OR b AND c` means `(a OR b) AND c`: **left to right, no precedence**
- a string can contain spaces and keywords: `'Black and Decker'` is one value
- flags can be mixed in. AND / OR are case-insensitive

**Say:** "Left to right is unusual, because most languages do AND first. I'll make sure the agent doesn't use normal
precedence or Python's `eval`."

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "So `a OR b AND c` is `(a OR b) AND c`, strictly left to right?" | The opposite of normal precedence, so confirm it out loud | Yes |
| "A comparison on a missing field is false. Does that include `!=`?" | `None != 'US'` would otherwise be true | Yes, false |
| "What if the types don't match, like `'big' > 10000`?" | Python raises an error there | Assume false, no crash, and say so |
| "Can numbers be decimals?" | `int` vs `float` | Yes, `99.5`. Use float |
| "Is the literal on the left allowed for `>` and `<` too, or only `=` and `!=`?" | Decides how general the comparison is | The spec only says `=` and `!=`. Looking up both sides the same way covers all of them anyway |
| "Are spaces always around operators, or can I see `amount>=99.5`?" | Decides whether splitting on spaces is enough | Don't rely on spaces. The tokenizer handles both |
| "Can a string contain a quote character?" | Would need escape handling | Not mentioned. Assume no |
| "Are string comparisons case-sensitive?" | Decides whether to lower-case values | Yes, case-sensitive |

### 2. Design block
Keep the Part 1 class, and add this design under the Part 1 design:
```python
"""
APPROACH: comparisons + AND / OR
Two steps: split the condition into tokens, then evaluate the tokens left to right.

tokenize(text): walk the text one character at a time and build a list of tokens.
  - a space: skip it
  - a quote: a string. Take everything up to the closing quote as ONE token, keeping the quotes,
    so 'Black and Decker' stays one token and we can still tell it's a string later
  - = ! < or >: an operator. If the next character is =, it's part of it (>=, <=, !=)
  - anything else is a word (a field, a number, AND, OR). It ends at a space, a quote or an operator
  e.g. merchant = 'Black and Decker' OR amount>=99.5
    -> merchant | = | 'Black and Decker' | OR | amount | >= | 99.5

add_rule: store the condition's tokens instead of the raw text.

Evaluating the tokens, STRICTLY LEFT TO RIGHT (no AND-before-OR):
  Read the first condition. That's the running result.
  While there are tokens left: read AND or OR (any case), read the next condition,
  and combine it with the running result.
  e.g. trusted_partner OR fraud_flag AND amount > 100, with trusted_partner true and amount 50
    true OR false = true, then true AND (50 > 100 is false) = false -> no match
    (normal precedence would say true OR (...) = true, which is wrong here)

Reading one condition (it also tells the loop where the next token starts):
  - if the token after it is an operator, it's a comparison: 3 tokens, e.g. amount > 100
  - otherwise it's a flag, like Part 1: 1 token

Turning a token into a value:
  - quoted -> the text without quotes      - a number -> a number (99.5 is allowed)
  - anything else is a field -> its value in the transaction, or nothing if it's missing
  Both sides of a comparison go through this, so 'RU' = country works like country = 'RU'.

Comparing: get both values.
  - if either is missing -> false, even for !=
  - if the types can't be compared (e.g. 'big' > 10000) -> false, don't crash
  e.g. country != 'US' with no country in the transaction -> false

No eval, no regex, no new classes.
"""
```
**Say:** "The tokenizer is the part that makes quoted strings safe: once `'Black and Decker'` is one token, its 'and'
can never be read as AND. The running `result` is exactly what left to right means."

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| Use `eval` or Python's `ast` | "That gives AND-before-OR, and it's unsafe." Reject |
| Build an AST or a Parser class | "Left to right needs only a running result." Reject as over-engineering |
| Split on spaces to tokenize | "`'Black and Decker'` would become 3 tokens." Reject |
| "What about escaped quotes inside strings?" | Good question: ask the interviewer, then decide (assume none) |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton
One empty function per step in the design, under the class. Each returns what the loop needs:
```python
def tokenize(text):
    pass  # -> list of token strings

def evaluate_tokens(tokens, transaction):
    pass  # -> True / False, left to right

def condition(tokens, i, transaction):
    pass  # -> (True / False, index of the next token)

def value(token, transaction):
    pass  # -> the string, the number, or the field's value (None if missing)

def compare(left, op, right, transaction):
    pass  # -> True / False
```
**Say:** "`condition` returns where it stopped as well as the answer. That's how the loop knows whether to skip one
token (a flag) or three (a comparison)."

### 4. Prompt
Two steps, checking each one:
> Fill in only `tokenize`, following the design. Nothing else yet.

Check it: `print(tokenize("merchant = 'Black and Decker' OR amount>=99.5"))` should match the example in the design.
> Now fill in the rest of the skeleton, and change `add_rule` and `evaluate` to use it, as the design describes.
> Strictly left to right, and no eval.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| `eval(...)`, or building a Python expression | AND-before-OR precedence, and unsafe | "No eval. A running result, left to right." |
| Split on OR first, then AND | That's precedence | "`a OR b AND c` is `(a OR b) AND c`." |
| `condition.split()` to tokenize | `'Black and Decker'` becomes 3 tokens | "Quoted strings must be one token." |
| Only handles the field on the left | `'RU' = country` fails | "Put both sides through `value()`." |
| `transaction.get(field) != value` | A missing field gives `None != 'US'` = **True** | "A missing field makes it false, even for `!=`." |
| `int(token)` | Crashes on `99.5` | "Use `float`." |
| No `try` around the comparison | `'big' > 10000` crashes | "A type mismatch is false." |
| `==` in the operator list | The spec uses `=` | "The operator is a single `=`." |
| A Token class, an AST, a Parser class | Not in the plan | "Plain string tokens and small functions, as in the design." |

### 6. Test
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
**When a rule fails:** `print(tokenize(...))` on its condition first. Most bugs here are bad tokens.

### 7. Reference (22/22 for Parts 1–2)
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

---

## Part 3: parentheses

### 1. Read and clarify
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "Parentheses group conditions and can nest. Outside a group it's still left to right. Parentheses inside a quoted string are just characters."
- **Example by hand:** `BLOCK if trusted_partner OR (fraud_flag AND amount > 100)`, with `fraud_flag` true and `amount` 50. The group first: true AND false = false. Then false OR false = false. So ACCEPT.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- `trusted_partner OR (fraud_flag AND amount > 100)`: the group is worked out first, as one value
- groups nest to any depth: `... AND (amount > 500 OR (card_type = 'prepaid' AND new_card))`
- `'Toys (R) Us'` is a string, not a group
- inside a group, it's the same left-to-right rule

**Say:** "A group behaves like a single condition. So when `condition` sees a `(`, it can evaluate everything inside
as a whole expression. That's recursion, and it handles nesting for free. Quoted strings are already single tokens,
so their parentheses never reach the evaluator."

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "Inside parentheses, is it still left to right?" | Confirms the group uses the same loop | Yes |
| "How deep can nesting go?" | Recursion has a depth limit | Any depth. Recursion is fine for real rules |
| "Can a rule start with a group, or be only a group, like `BLOCK if (a OR b)`?" | The group can't assume a field comes first | Yes, both |
| "Parentheses inside a string, like `'Toys (R) Us'`, are just text?" | The tokenizer must read quotes first | Yes |

### 2. Design block
```python
"""
APPROACH: parentheses
A group in parentheses is just one more kind of condition. Three small changes; everything else stays.

1. Tokenizing: ( and ) are tokens of their own, and a word ends at them.
   e.g. (fraud_flag AND amount > 100)  ->  ( | fraud_flag | AND | amount | > | 100 | )
   'Toys (R) Us' is still one token, because the quote is read first.

2. The left-to-right loop now also stops at a ). It says where it stopped.
   For a whole rule, run the loop from the start.

3. Reading one condition: if the token is (, run the left-to-right loop on what's inside.
   Its answer is this condition's value. Then skip the ) it stopped at.

  e.g. trusted_partner OR (fraud_flag AND amount > 100), with fraud_flag true and amount 50
    trusted_partner is missing -> false
    OR, then a ( -> inside: true AND (50 > 100 is false) = false, stop at the )
    false OR false = false -> no match -> ACCEPT
  Nested groups work too: the loop reads a condition, the condition finds a (, and runs the loop again.
"""
```

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| Rewrite everything as a recursive-descent parser with precedence levels | "There's still no precedence, only groups." Reject |
| Find the matching `)` by counting on the raw text | "That breaks on `'Toys (R) Us'`. Work on tokens." Reject |
| "Make sure the `)` is skipped after a group" | Accept: it's already in the plan, so point to the line |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton
One new function. The left-to-right loop moves into it:
```python
def expression(tokens, i, transaction):
    pass  # -> (True / False, index where it stopped: the end, or a ")")
```
**Say:** "It returns where it stopped, the same way `condition` does, so a group can skip past its `)`."

### 4. Prompt
> Fill in `expression` and make the other two changes in the design (`tokenize`, and the group case in
> `condition`). Don't change anything else, and don't add a parser class.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| Regex or `str.find(")")` on the raw rule | Breaks on nesting and on `'Toys (R) Us'` | "Work on tokens, not the raw string. Recursion handles nesting." |
| A full rewrite into an AST or Parser class | Not the plan, and it risks breaking what passes | "Only the three changes." |
| The `)` isn't skipped after a group | The outer loop reads `)` as an operator | "Return the index plus one." |
| AND first inside the group | The same left-to-right rule applies | "Inside the group it's the same loop." |

### 6. Test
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

### 7. Reference (27/27 for Parts 1–3): the changes
```python
# tokenize: a new branch before the operator branch, and words stop at parentheses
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
    ...  # comparison and flag, unchanged
```

---

## Part 4: NOT and IN

### 1. Read and clarify
**Confirm the problem first, before any questions.** Say it back, walk an example through by hand, then check:
- **In my words:** "NOT negates the single thing right after it: a flag, a comparison or a group. It binds tighter than AND/OR. IN checks whether a field's value is in a list of literals."
- **Example by hand:** `BLOCK if NOT verified AND amount > 1000`, with `verified` false and `amount` 5000. NOT covers only `verified`: NOT false = true, then true AND true = true. So BLOCK. With `amount` 10 it's ACCEPT.
- **Then ask:** "Is that how you read it?" Fix any misunderstanding now, before it turns into code.

Rules:
- `NOT verified AND amount > 1000` = `(NOT verified) AND amount > 1000`
- `NOT (country IN ('US', 'CA'))`: NOT on a group
- `NOT NOT fraud_flag` is allowed
- `merchant IN ('Casino Royale', 'Crypto and Co')`: strings or numbers, and one item is allowed
- `not` / `in` are case-insensitive

**Clarifying questions** (ask the interviewer before any code, and say why you're asking):

| Ask | Why it matters | Answer (from the spec, or assume and say so) |
|---|---|---|
| "So `NOT a AND b` is `(NOT a) AND b`?" | Confirms NOT takes one operand | Yes, NOT binds tighter |
| "`NOT verified` when `verified` is missing: the flag is false, so NOT makes it true?" | NOT on a missing field flips to true | Yes |
| "`NOT country = 'US'` when `country` is missing is then true too. Is that what you want?" | Shows you followed the missing-field rule through | Yes. NOT just flips the answer |
| "A missing field with `IN`?" | Same as other comparisons | False |
| "Can an IN list have one item, mix strings and numbers, or be empty?" | Decides the list parsing | One item and mixed: yes. Empty: not mentioned, assume no |
| "Can NOT repeat, like `NOT NOT fraud_flag`?" | NOT must handle another NOT after it | Yes |

### 2. Design block
```python
"""
APPROACH: NOT and IN
Both are new kinds of condition. The AND / OR loop doesn't change.

1. Tokenizing: a comma is a token of its own too, like ( and ).
   e.g. merchant IN ('A', 'B')  ->  merchant | IN | ( | 'A' | , | 'B' | )

2. Reading one condition, checked FIRST: if the token is NOT (any case),
   read just the ONE condition after it and flip its answer.
   Only one condition, not the rest of the rule, so NOT binds tighter than AND / OR.
   e.g. NOT verified AND amount > 1000  ->  (NOT verified), then the AND loop carries on as usual
   e.g. NOT NOT fraud_flag  ->  the condition after the first NOT is another NOT, which works the same way

3. Reading one condition, checked NEXT (before the group check): if the token after it is IN (any case),
   look up the field, then turn every token between ( and ) into a value, skipping the commas.
   True if the field exists and its value is in that list. Continue after the ).
   e.g. amount IN (100, 99.5) with amount 100 -> true (100 equals 100.0)
   It has to come before the group check, or the list would be read as a group of conditions.
"""
```

**Then run it past the agent (no code yet).** This is the "in partnership with the AI" part: it reviews your plan, and you decide what to take.
> Here's my plan in the design above. Don't write code yet. Is anything unclear, or is there a case it gets wrong? Don't suggest extra features.

| If it suggests | Your call, out loud |
|---|---|
| Treat NOT as an operator with the lowest precedence | "The spec says it binds tighter than AND / OR." Reject |
| Parse IN with a regex on the raw text | "We already have tokens." Reject |
| "IN must be checked before the group check" | Accept: it's in the plan, and it's why the order matters |

If you take a suggestion, update the design first, so it's still the spec.

### 3. Skeleton
Nothing to add. NOT and IN are new cases inside `condition`, and the comma is a change in `tokenize`.
**Say:** "No new functions. Both are just new kinds of condition."

### 4. Prompt
> Make the changes in the design: the comma in `tokenize`, then the NOT and IN cases at the top of `condition`,
> in that order. Don't change anything else.

### 5. Check the agent's output
| If you see | Problem | Say |
|---|---|---|
| NOT calls `expression` | `NOT verified AND x` becomes `NOT (verified AND x)` | "NOT takes one operand. Call `condition`." |
| The IN check comes after the `(` check | The list is evaluated as a group of conditions | "Check IN first." |
| No `,` token | `'US',` sticks to the comma, or the list parses wrong | "Commas are their own tokens." |
| Values compared with their quotes | `'X'` never equals `X` | "Use `value()`." |
| A missing field with IN gives True | It should be false | "Missing field, false." |

### 6. Test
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

### 7. Reference: the whole file (35/35 for Parts 1–4)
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
