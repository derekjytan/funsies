import csv                                     # read collection.csv and write buylist.csv
import os                                      # read the token from an environment variable

import requests                                # HTTP calls; handles URL encoding and JSON for us

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"  # README; keep the trailing /
TOKEN = os.environ["BEST_DEAL_TOKEN"]          # README: export BEST_DEAL_TOKEN=...; fails fast if missing


def main():
    total = 0                                  # Part 1: Vendor A total
    total_best = 0                             # Part 2a: best-offer total
    no_offer = []                              # Part 1: cards Vendor A has no offer for
    rows = []                                  # Part 2b: one row per card for buylist.csv
    with open("../collection.csv", newline="") as f:   # the collection lives one folder up; newline="" per csv docs
        for card in csv.DictReader(f):         # each row as a dict keyed by the header
            set_code, number, finish = card["card_id"].split("_")   # TRG1_01_NF -> the parts the API needs

            # Part 2a: same API shape for both vendors. None = no offer (not the same as 0)
            offers = {}                        # vendor -> offer for this card (or None)
            for vendor in ["vendor-a", "vendor-b"]:   # same request for both, so loop instead of copy-paste
                response = requests.get(BASE_URL + vendor + "/buylist",   # no leading /, or the exercise path is lost
                                        params={"name": card["name"], "finish": finish,   # params= URL-encodes spaces
                                                "set_code": set_code},     # set_code = exact printing (duplicate names)
                                        headers={"Authorization": f"Bearer {TOKEN}"})   # required on every request

                offers[vendor] = None          # start as "no offer"; set only if we find one
                if response.status_code == 200:                  # issue: 404 = printing unknown, so no offer
                    for listing in response.json()["listings"] or []:     # one listing per condition; null = not buying
                        if listing["condition"] == card["condition"]:     # only the condition we own
                            offers[vendor] = listing["offer"]             # price per copy

            offer_a = offers["vendor-a"]       # Vendor A's offer, or None
            offer_b = offers["vendor-b"]       # Vendor B's offer, or None
            qty = int(card["qty_owned"])       # CSV gives strings; we need a number to multiply

            # Part 1: Vendor A total, and note cards with no offer (ignore want)
            if offer_a is None:                # no offer from A (404, null, or no matching condition)
                no_offer.append(card["card_id"])   # issue task 3: note it
            else:
                total += offer_a * qty         # issue: sum(offer_a × qty_owned)

            # Part 2a: pick the higher offer (B only if strictly higher, so a tie goes to Vendor A)
            if offer_b is not None and (offer_a is None or offer_b > offer_a):   # B has an offer and beats A (or A has none)
                best_vendor, best_offer = "Vendor B", offer_b
            elif offer_a is not None:          # A has an offer and B doesn't beat it (ties land here)
                best_vendor, best_offer = "Vendor A", offer_a
            else:
                best_vendor, best_offer = None, None   # neither is buying; keep the row anyway

            if best_offer is not None:         # skip cards nobody is buying
                total_best += best_offer * qty         # issue: recompute with best offer × qty_owned

            print(card["card_id"], card["condition"], qty, offer_a, offer_b, best_vendor, best_offer)   # one line per card to check by eye

            # Part 2b: mark unavailable quotes explicitly; written to the CSV after the loop
            rows.append({"card_id": card["card_id"], "condition": card["condition"],   # identify the row
                         "qty_owned": card["qty_owned"],                              # how many we own
                         "offer_a": "N/A" if offer_a is None else offer_a,            # issue: mark unavailable explicitly
                         "offer_b": "N/A" if offer_b is None else offer_b,            # same for B
                         "best_vendor": "N/A" if best_vendor is None else best_vendor,   # neither buying -> N/A
                         "best_offer": "N/A" if best_offer is None else best_offer})     # convert only here; comparisons need None

    print(f"Total (Vendor A): {total:.2f}")    # Part 1 result; :.2f hides float noise
    print("No offer from Vendor A:", no_offer) # issue: display these with the total
    print(f"Total (best offer): {total_best:.2f}")   # Part 2a result

    # Part 2b: write the buylist CSV (newline="" per the Python csv docs)
    with open("buylist.csv", "w", newline="") as f:  # "w" = overwrite; newline="" avoids blank lines on Windows
        writer = csv.DictWriter(f, fieldnames=["card_id", "condition", "qty_owned",
                                               "offer_a", "offer_b", "best_vendor", "best_offer"])   # the issue's exact columns and order
        writer.writeheader()                   # header row first
        writer.writerows(rows)                 # then all the card rows
    print(len(rows), "rows written")           # issue: should be all 15


if __name__ == "__main__":                     # run main() only when this file is run directly
    main()
