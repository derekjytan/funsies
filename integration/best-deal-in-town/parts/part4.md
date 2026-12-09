# Part 4: Identify arbitrage opportunities

> **Reconstructed.** Only the title and the 4a/4b split are real, plus the output file
> names `arbitrage_collection.csv` and `arbitrage_all.csv` from the real `.gitignore`.
> The rules below are a guess.

An arbitrage opportunity is a card you can buy from one vendor and sell to another for
more, in the same condition. Wait for your interviewer to introduce each subsection.

## 4a: Cards in your collection

For each distinct printing in `collection.csv` and each condition `NM`, `LP`, `MP`, `HP`:

1. Find the cheapest `search` listing across Vendors A, B and C with `stock` above 0.
2. Find the highest `buylist` offer across Vendors A, B and C with `want` above 0.
3. If the offer is higher than the price, it's an opportunity. Profit is `offer - price`
   per copy.

Ties go to Vendor A, then B, then C. Write `arbitrage_collection.csv`, sorted by profit
(highest first), then `card_id`, then condition order:

```
card_id,condition,buy_vendor,sell_vendor,profit
```

## 4b: Every card

Do the same for every card in the Card Database and write `arbitrage_all.csv` (same
columns, same sort). There's no "list all cards" endpoint, so work out how to discover
every card, then every printing of it. Mind the Card Database rate limit.

<details>
<summary>Hint (only if stuck for 5+ minutes)</summary>

Reread what Vendor C's search returns for any query. Then look at what
`GET /cards?name=` returns.

</details>

---

*Practice checks:* `python3 ../check.py 4a` and `python3 ../check.py 4b`.
