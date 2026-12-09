# Part 1: Estimate your collection's value with Vendor A

Each vendor publishes a **buylist**, the price they will pay to buy cards from you. Use
Vendor A's buylist to estimate the value of your collection.

Each row in [collection.csv](../collection.csv) has a `card_id` in the format
`{SET_CODE}_{COLLECTOR_NUMBER}_{FINISH}`. For example, `TRG1_01_NF` has set code `TRG1`,
collector number `01`, and finish `NF`.

A **printing** is the exact edition of a card, identified by set, collector number, and
finish. `NF` means nonfoil and `F` means foil. **Condition** describes the copy: `NM`
(near mint), `LP` (lightly played), `MP` (moderately played), or `HP` (heavily played).

Read the supplied `collection.csv` and display the cash total, plus any cards without an
offer. This part reads a CSV; it does not require writing an output CSV.

**Tasks:**

1. For each card in `collection.csv`, call Vendor A's buylist endpoint using the card's
   name, finish code, and set code.
2. Select the listing matching the row's condition.
3. Note which cards Vendor A has no offer for.
4. Calculate your collection's estimated cash value as `sum(offer_a × qty_owned)`.

**Things to watch out for:**

- Use the [API reference](../API_REFERENCE.md) for Vendor A's request and response format.
- Pass `set_code` so duplicate card names resolve to the correct printing.
- A buylist 404 means the requested printing is unknown. A response with
  `"listings": null` means there is no buylist offer.
- Send the `Authorization` header on every request and use the same exercise token
  throughout.
- Assume vendors buy an unlimited quantity of any card they have an offer for; ignore
  `want`.

You do not need to write a CSV for this part. Continue extending this program when your
interviewer allows you to advance to the next part: [Part 2](part2.md)

---

*Practice check (not part of the issue):* `python3 main.py > out.txt` then
`python3 ../check.py 1 out.txt`
