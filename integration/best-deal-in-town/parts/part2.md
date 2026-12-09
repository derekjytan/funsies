# Part 2: Compare Vendor B, then write the buylist CSV

Extend your program from Part 1 to compare a second vendor and save your results. Wait for
your interviewer to introduce each subsection.

## Part 2a: Compare with Vendor B

**Tasks:**

1. Fetch Vendor B's buylist offer for every collection row using its name, finish, and set
   code. Vendor B uses the same API shape as Vendor A.
2. Retain both vendors' offers and choose the highest available offer for each row.
3. Recompute the collection's estimated cash value using the best offer × `qty_owned` for
   each row.

**Things to watch out for:**

- Match the same printing and condition at both vendors.
- An unavailable offer is different from a real zero offer. Retain rows even when one or
  both vendors have no quote.
- Either vendor is acceptable when the best offers are tied; use a consistent policy.
- Continue ignoring buylist `want` and using the same exercise token.

## Part 2b: Write the CSV

Save all 15 collection rows to `buylist.csv` with these columns:

```
card_id,condition,qty_owned,offer_a,offer_b,best_vendor,best_offer
```

`offer_a`, `offer_b`, and `best_offer` are **cash offers per copy**. Calculate the
collection's cash total using `qty_owned`.

Preserve both vendors' quotes after selecting the winner. Mark unavailable quotes
explicitly, and retain a row even when neither vendor has an offer.

See the [API reference](../API_REFERENCE.md) for endpoint details.

---

*Practice checks (not part of the issue):* `python3 ../check.py 2a out.txt` and
`python3 ../check.py 2b`. Any non-numeric marker works for unavailable quotes
(`unavailable`, `N/A`, empty), and `best_vendor` may be written `A` or `Vendor A`.
