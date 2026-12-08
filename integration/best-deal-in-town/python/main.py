import csv
import os

import requests

# From the starter (matches the README). Keep the trailing / so "vendor-a/buylist" can be appended.
BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
# The starter used .get(..., ""). [...] fails straight away with KeyError if the token
# isn't exported, instead of a confusing 401 later.
TOKEN = os.environ["BEST_DEAL_TOKEN"]


def main():
    # Part 1's outputs: the Vendor A total and the cards Vendor A won't buy.
    total = 0
    no_offer = []
    # Part 2a: the best-offer total.
    total_best = 0
    # issue #5 (2b) wants all 15 rows saved to buylist.csv. Collect one dict per card
    # in the loop, and write them all at once after the loop.
    rows = []

    # Read the collection one row at a time, each row as a dict keyed by the header.
    with open("../collection.csv", newline="") as f:
        for card in csv.DictReader(f):
            # The card_id holds the set code, collector number and finish (TRG1_01_NF).
            set_code, number, finish = card["card_id"].split("_")

            # the issue says "Vendor B uses the same API shape as Vendor A", so the only
            # difference is the vendor in the URL. Loop over both vendors instead of copying
            # the request, and keep each vendor's offer in a dict (issue task 2: keep both).
            offers = {}
            for vendor in ["vendor-a", "vendor-b"]:
                # the URL was "vendor-a/buylist". Now it's built from the vendor,
                # with the same name, finish and set_code, so we match the same printing at both.
                response = requests.get(BASE_URL + vendor + "/buylist",
                                        params={"name": card["name"], "finish": finish, "set_code": set_code},
                                        headers={"Authorization": f"Bearer {TOKEN}"})

                # this was offer_a = None / offer_a = listing["offer"]. Same logic
                # (404, null or no matching condition all mean no offer), but stored per
                # vendor. None means unavailable, which the issue says is not the same as 0.
                offers[vendor] = None
                if response.status_code == 200:
                    for listing in response.json()["listings"] or []:
                        if listing["condition"] == card["condition"]:
                            offers[vendor] = listing["offer"]

            # pull the two offers out. offer_a keeps Part 1's name, so Part 1's total
            # and no-offer code below doesn't change at all.
            offer_a = offers["vendor-a"]
            offer_b = offers["vendor-b"]

            # Part 1: Vendor A total, and note the cards Vendor A won't buy (ignore want).
            qty = int(card["qty_owned"])
            if offer_a is None:
                no_offer.append(card["card_id"])
            else:
                total += offer_a * qty

            # pick the highest available offer. B wins only if it has an offer and it's
            # strictly higher than A's (or A has none), so a tie always goes to A. That's the
            # "consistent policy" the issue asks for. If neither is buying, keep the row with
            # no best; the issue says to keep rows even when neither vendor has a quote.
            if offer_b is not None and (offer_a is None or offer_b > offer_a):
                best_vendor, best_offer = "Vendor B", offer_b
            elif offer_a is not None:
                best_vendor, best_offer = "Vendor A", offer_a
            else:
                best_vendor, best_offer = None, None

            # issue task 3, the best offer × qty_owned. Skip cards nobody buys rather
            # than counting them as 0.
            if best_offer is not None:
                total_best += best_offer * qty

            # the print now also shows B's offer and the winner, to check by eye.
            print(card["card_id"], card["condition"], qty, offer_a, offer_b, best_vendor, best_offer)

            # save this card's row. The issue says to "mark unavailable quotes explicitly",
            # so None becomes "N/A" instead of a blank cell. Convert only here: the comparison
            # above still needs None.
            rows.append({"card_id": card["card_id"], "condition": card["condition"],
                         "qty_owned": card["qty_owned"],
                         "offer_a": "N/A" if offer_a is None else offer_a,
                         "offer_b": "N/A" if offer_b is None else offer_b,
                         "best_vendor": "N/A" if best_vendor is None else best_vendor,
                         "best_offer": "N/A" if best_offer is None else best_offer})

    # Part 1 and 2a results.
    print(f"Total (Vendor A): {total:.2f}")
    print("No offer from Vendor A:", no_offer)
    print(f"Total (best offer): {total_best:.2f}")

    # write buylist.csv once every row is ready. fieldnames fixes the issue's exact
    # columns and order. newline="" is what every csv example on Google uses (no blank lines between rows).
    with open("buylist.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["card_id", "condition", "qty_owned",
                                               "offer_a", "offer_b", "best_vendor", "best_offer"])
        writer.writeheader()
        writer.writerows(rows)
    # quick check against the issue's "all 15 collection rows".
    print(len(rows), "rows written")


if __name__ == "__main__":
    main()
