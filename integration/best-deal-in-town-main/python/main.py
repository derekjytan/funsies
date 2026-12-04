import json
import os
import csv
import requests
import urllib.error
import urllib.request

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = os.environ.get("BEST_DEAL_TOKEN", "")


def main():
    # This local example checks that your starter runs. No API request is made.
    example = json.loads('{"message": "Best Deal in Town starter is ready."}')
    print(example["message"])

    # Begin your solution here when your interviewer provides the task.
    total = 0
    rows = []  # Part 2b: one row per card for buylist.csv
    with open("../collection.csv") as f:
        for card in csv.DictReader(f):
            # TRG1_01_NF -> set code, collector number, finish
            set_code, number, finish = card["card_id"].split("_")

            # Part 2a: same request as Part 1, now for both vendors.
            # None means "this vendor isn't buying my card in this condition".
            offers = {}
            for vendor in ["vendor-a", "vendor-b"]:
                response = requests.get(BASE_URL + vendor + "/buylist",
                                        params={"name": card["name"], "finish": finish, "set_code": set_code},
                                        headers={"Authorization": f"Bearer {TOKEN}"})
                data = response.json()

                offers[vendor] = None
                for listing in data["listings"] or []:
                    if listing["condition"] == card["condition"]:
                        offers[vendor] = listing["offer"]

            offer_a = offers["vendor-a"]
            offer_b = offers["vendor-b"]

            # Part 1: collection value with Vendor A
            if offer_a is not None:
                total += offer_a * int(card["qty_owned"])

            # Part 2a: pick the higher offer (a tie goes to Vendor A)
            if offer_b is not None and (offer_a is None or offer_b > offer_a):
                best_vendor, best_offer = "Vendor B", offer_b
            elif offer_a is not None:
                best_vendor, best_offer = "Vendor A", offer_a
            else:
                best_vendor, best_offer = None, None

            print(card["card_id"], card["condition"], card["qty_owned"], offer_a, offer_b, best_vendor, best_offer)

            # Part 2b: save the row; written to the CSV after the loop
            rows.append({"card_id": card["card_id"], "condition": card["condition"],
                         "qty_owned": card["qty_owned"], "offer_a": offer_a, "offer_b": offer_b,
                         "best_vendor": best_vendor, "best_offer": best_offer})

    print(f"Total (Vendor A): {total:.2f}")

    # Part 2b: write the buylist CSV (newline="" per the Python csv docs)
    with open("buylist.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["card_id", "condition", "qty_owned",
                                               "offer_a", "offer_b", "best_vendor", "best_offer"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
