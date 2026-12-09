# Part 3: Find the best price to buy cards

> **Reconstructed.** The real issue text isn't available. A candidate who had this
> question described Part 3 as: use the `search` endpoints of Vendors A, B and C and find
> the best price among them that matches the conditions. The exact task below is a guess
> built on that.

Now look at the other side of the market: what would it cost to buy cards instead of
selling them? Each vendor's `search` endpoint lists the prices it sells at, with stock.

**Tasks:**

1. For each row in `collection.csv`, look up the same printing at Vendors A, B and C using
   their `search` endpoints.
2. Consider only listings in the row's condition with `stock` above 0.
3. Report the cheapest price and which vendor it's from, or that the card is unavailable.
4. Report the total cost of buying one copy of each available row at its cheapest price.

**Things to watch out for:**

- Vendor C uses a free-text search and returns its whole catalog. Match the exact name,
  set code and finish yourself; the top result isn't necessarily your card.
- A listing with `stock: 0` can't be bought, however cheap it is.
- Either vendor is fine when prices tie.

---

*Practice check:* `python3 ../check.py 3 out.txt` looks for each row's card id on a line
with its cheapest price, and for the total.
