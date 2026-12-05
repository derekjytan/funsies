"""Usage: python run_tests.py N   (runs Parts 1..N, default 1)

Don't read this file ahead of time; the test inputs give away later parts.
"""
import sys

from solution import RuleProcessor

A, B = "ACCEPT", "BLOCK"


def run(rules, transactions):
    p = RuleProcessor()
    for rule in rules:
        p.add_rule(rule)
    return p.process(transactions)


TESTS = {
    1: [
        ("first matching rule wins",
         ["BLOCK if fraud_flag", "ACCEPT if trusted_partner"],
         [{"fraud_flag": True, "trusted_partner": True},
          {"fraud_flag": False, "trusted_partner": True}],
         [B, A]),
        ("insertion order matters",
         ["ACCEPT if trusted_partner", "BLOCK if fraud_flag"],
         [{"fraud_flag": True, "trusted_partner": True}],
         [A]),
        ("no match and missing field default to ACCEPT",
         ["BLOCK if fraud_flag"],
         [{}, {"fraud_flag": False}],
         [A, A]),
        ("keywords are case-insensitive",
         ["block IF fraud_flag", "accept if trusted_partner"],
         [{"fraud_flag": True}, {"trusted_partner": True}],
         [B, A]),
        ("non-bool truthy / falsy values",
         ["BLOCK if fraud_flag"],
         [{"fraud_flag": v} for v in (0, "", None, [], 1, "yes", "false")],
         [A, A, A, A, B, B, B]),
        ("field name containing 'if'",
         ["BLOCK if verified_identifier"],
         [{"verified_identifier": True}, {"verified": True}],
         [B, A]),
        ("extra whitespace around tokens",
         ["  BLOCK   if   fraud_flag  "],
         [{"fraud_flag": True}],
         [B]),
        ("field names are case-sensitive",
         ["BLOCK if Fraud_Flag"],
         [{"fraud_flag": True}],
         [A]),
        ("no rules",
         [],
         [{"fraud_flag": True}],
         [A]),
        ("no transactions",
         ["BLOCK if fraud_flag"],
         [],
         []),
    ],
    2: [
        ("comparisons, AND / OR, literal on either side",
         ["BLOCK if amount > 10000",
          "ACCEPT if country = 'US' AND amount <= 500",
          "BLOCK if 'RU' = country OR card_type = 'prepaid'",
          "BLOCK if amount >= 1000"],
         [{"amount": 20000, "country": "US"},
          {"amount": 300, "country": "US", "card_type": "prepaid"},
          {"amount": 300, "country": "RU"},
          {"amount": 300, "country": "CA", "card_type": "prepaid"},
          {"amount": 1500, "country": "CA", "card_type": "credit"},
          {"amount": 999, "country": "CA", "card_type": "credit"}],
         [B, A, B, B, B, A]),
        ("floats and !=",
         ["BLOCK if amount > 10000", "BLOCK if currency != 'USD'"],
         [{"amount": 10000.5, "currency": "USD"},
          {"amount": 10000, "currency": "USD"},
          {"amount": 5, "currency": "EUR"}],
         [B, A, B]),
        ("float literal",
         ["BLOCK if amount >= 99.5"],
         [{"amount": 99.5}, {"amount": 99.4}],
         [B, A]),
        ("AND fails, later rule decides",
         ["ACCEPT if country = 'US' AND amount <= 500", "BLOCK if amount > 0"],
         [{"country": "US", "amount": 500}, {"country": "US", "amount": 600}],
         [A, B]),
        ("AND / OR left to right, no precedence (1)",
         ["BLOCK if trusted_partner OR fraud_flag AND amount > 100"],
         [{"trusted_partner": True, "fraud_flag": False, "amount": 50},
          {"trusted_partner": True, "fraud_flag": False, "amount": 500}],
         [A, B]),
        ("AND / OR left to right, no precedence (2)",
         ["BLOCK if fraud_flag AND amount > 100 OR trusted_partner"],
         [{"fraud_flag": False, "trusted_partner": True},
          {"fraud_flag": True, "amount": 5}],
         [B, A]),
        ("lowercase and / or",
         ["BLOCK if fraud_flag and amount > 100 or country = 'RU'"],
         [{"fraud_flag": True, "amount": 500},
          {"country": "RU"},
          {"fraud_flag": True, "amount": 5}],
         [B, B, A]),
        ("keywords inside string literals",
         ["BLOCK if merchant = 'Black and Decker' OR merchant = 'Sand OR Sea'"],
         [{"merchant": "Black and Decker"},
          {"merchant": "Sand OR Sea"},
          {"merchant": "Black"}],
         [B, B, A]),
        ("string values are case-sensitive",
         ["BLOCK if country = 'us'"],
         [{"country": "US"}, {"country": "us"}],
         [A, B]),
        ("comparison on missing field is false",
         ["BLOCK if amount > 10", "BLOCK if country != 'US'"],
         [{"currency": "USD"}],
         [A]),
        ("type mismatch is false, no crash",
         ["BLOCK if amount > 10000"],
         [{"amount": "big"}],
         [A]),
        ("literal on the left with !=",
         ["BLOCK if 'US' != country"],
         [{"country": "US"}, {"country": "CA"}],
         [A, B]),
    ],
    3: [
        ("parentheses override left to right",
         ["BLOCK if trusted_partner OR (fraud_flag AND amount > 100)"],
         [{"trusted_partner": True, "fraud_flag": False, "amount": 50},
          {"fraud_flag": True, "amount": 50},
          {"fraud_flag": True, "amount": 150}],
         [B, A, B]),
        ("group first, then more terms",
         ["BLOCK if (fraud_flag OR new_card) AND amount > 100 OR trusted_partner"],
         [{"new_card": True, "amount": 500},
          {"new_card": True, "amount": 5},
          {"trusted_partner": True}],
         [B, A, B]),
        ("nested parentheses",
         ["BLOCK if country = 'CA' AND (amount > 500 OR (card_type = 'prepaid' AND new_card))"],
         [{"country": "CA", "amount": 600},
          {"country": "CA", "amount": 50, "card_type": "prepaid", "new_card": True},
          {"country": "CA", "amount": 50, "card_type": "prepaid", "new_card": False},
          {"country": "US", "amount": 600}],
         [B, B, A, A]),
        ("parentheses inside string literal",
         ["BLOCK if (merchant = 'Toys (R) Us')"],
         [{"merchant": "Toys (R) Us"}, {"merchant": "Toys"}],
         [B, A]),
        ("redundant parentheses",
         ["BLOCK if ((fraud_flag))"],
         [{"fraud_flag": True}, {}],
         [B, A]),
    ],
    4: [
        ("NOT binds tighter than AND",
         ["BLOCK if NOT verified AND amount > 1000"],
         [{"verified": False, "amount": 5000},
          {"verified": True, "amount": 5000},
          {"verified": False, "amount": 10}],
         [B, A, A]),
        ("NOT of a missing flag",
         ["BLOCK if NOT verified"],
         [{}],
         [B]),
        ("NOT applies to a whole comparison",
         ["BLOCK if NOT amount > 10"],
         [{"amount": 11}, {"amount": 5}],
         [A, B]),
        ("double NOT",
         ["BLOCK if NOT NOT fraud_flag"],
         [{"fraud_flag": True}, {"fraud_flag": False}],
         [B, A]),
        ("IN list with keywords in values",
         ["BLOCK if merchant IN ('Casino Royale', 'Crypto and Co')"],
         [{"merchant": "Crypto and Co"}, {"merchant": "Crypto"}, {}],
         [B, A, A]),
        ("IN with numbers and a single item",
         ["BLOCK if amount IN (100, 99.5) OR code IN ('X')"],
         [{"amount": 100}, {"amount": 99.5}, {"code": "X"}, {"amount": 5}],
         [B, B, B, A]),
        ("NOT on a group",
         ["BLOCK if NOT (country IN ('US', 'CA'))"],
         [{"country": "US"}, {"country": "MX"}],
         [A, B]),
        ("lowercase not / in, mixed with AND",
         ["BLOCK if not trusted_partner and country in ('RU', 'KP')"],
         [{"country": "RU"}, {"country": "RU", "trusted_partner": True}, {"country": "US"}],
         [B, A, A]),
    ],
}


def main():
    upto = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    passed = total = 0
    for part in range(1, upto + 1):
        print(f"Part {part}")
        for name, rules, txs, want in TESTS[part]:
            total += 1
            try:
                got = run(rules, txs)
            except NotImplementedError:
                print(f"  TODO  {name}")
                continue
            except Exception as exc:
                print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
                print(f"        rules: {rules}")
                continue
            if got == want:
                passed += 1
                print(f"  PASS  {name}")
            else:
                print(f"  FAIL  {name}")
                print(f"        rules: {rules}")
                print(f"        txs:   {txs}")
                print(f"        got:   {got}")
                print(f"        want:  {want}")
    print(f"\n{passed}/{total} passed")


if __name__ == "__main__":
    main()
