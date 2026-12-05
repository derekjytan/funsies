# Transaction Rule Parser (AI-assisted round practice)

Write your code in `solution.py`. Run the tests for the parts you've unlocked:

    python run_tests.py 1      # Part 1 only
    python run_tests.py 2      # Parts 1 and 2
    ...

Only open `parts/part2.md` after Part 1 passes, and so on. Don't let the agent read ahead either.

## Overview

A payment processor screens each transaction against an ordered list of rules. Every rule has an ACTION and a CONDITION:

    <ACTION> if <CONDITION>

ACTION is ACCEPT or BLOCK. A transaction is a dict of field -> value:

    {"id": "t1", "amount": 250.0, "country": "US",
     "merchant": "Acme Books", "fraud_flag": False, "trusted_partner": True}

Build `RuleProcessor`:

    add_rule(rule)            append a rule string
    evaluate(transaction)     "ACCEPT" or "BLOCK"
    process(transactions)     list of evaluate() results, same order

Evaluation rules (all parts):

* Rules run in insertion order. The FIRST rule whose condition is true decides the outcome; later rules are not evaluated.
* If no rule matches, the outcome is "ACCEPT".
* A field missing from the transaction makes that condition false.
* Keywords (ACCEPT, BLOCK, if, AND, OR, NOT, IN) are case-insensitive. Field names and string values are case-sensitive.
* Input is guaranteed well-formed.

## Part 1: flag rules

A condition is a single field name. It is true when the field is present and truthy.

    BLOCK if fraud_flag
    ACCEPT if trusted_partner

## Example

    p = RuleProcessor()
    p.add_rule("BLOCK if fraud_flag")
    p.add_rule("ACCEPT if trusted_partner")

    p.evaluate({"fraud_flag": True, "trusted_partner": True})   ->  'BLOCK'
    p.evaluate({"trusted_partner": True})                       ->  'ACCEPT'
    p.evaluate({"amount": 20})                                  ->  'ACCEPT'
