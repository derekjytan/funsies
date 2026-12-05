### 2) Payout Routing

Implement a function `route_payout` that selects a partner to process a payout based on the following conditions:

1. The partner supports the requested country and currency.
2. The partner is available.
3. If a partner is not listed in the `availability` dictionary, it is considered available by default.

**Part 1: Load Balancing**

To ensure reliability and provide redundancy in case of failures, Stripe aims to avoid overloading any single partner with payouts.

The routing system should distribute payouts as evenly as possible across available partners.

Given a sequence of payouts for a particular `(country, currency)` combination, implement `route_payout` such that the load is balanced across eligible partners.

**Example**

Given the following routing configuration:

```python
routing = {
    ("US", "usd"): [
        "bank_corp",
        "treasury_inc",
        "nearstay"
    ],
    ("US", "eur"): [
        "bank_corp",
        "royal_money"
    ]
}
```

And a sequence of payouts:

```python
payouts = [
    ("US", "usd"),
    ("US", "usd"),
    ("US", "usd"),
    ("US", "usd"),
    ("US", "eur"),
    ("US", "eur")
]
```

The system should select eligible partners while keeping the number of payouts routed to each available partner as evenly distributed as possible.

**Part 2:**

Route based on percentages. For example, 70% load of USD in US should go to chase, 30% to bank_of_america
