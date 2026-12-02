import json
import os
import csv

import requests

BEST_DEAL_TOKEN=''

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = os.environ.get("BEST_DEAL_TOKEN", BEST_DEAL_TOKEN)

# example query
# GET /vendor-a/buylist?name=Hamlet Prince of Denmark&finish=NF&set_code=TRG1


# https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/vendor-a/buylist?name=Prospero the Enchanter&finish=NF&set_code=HSR1
# b'{"name":"Prospero the Enchanter","set_name":"Histories \\u0026 Romances","set_code":"HSR1","finish":"NF","listings":[{"condition":"NM","offer":2.75,"want":4},{"condition":"LP","offer":2.42,"want":1},{"condition":"MP","offer":2.06,"want":5},{"condition":"HP","offer":1.51,"want":5}]}\n'

# ['TRG1_01_NF', 'Hamlet Prince of Denmark', 'NM', '2']
# returns total sold
def find_min_price(row):
    pass

def process_card(row):
    request_headers = {
        'Authorization': f'Bearer {TOKEN}',
        # 'Content-Type': 'application/json' # Often needed for POST data
    }
    card_id, name, condition, qty_owned = row[0], row[1], row[2], row[3]
    set_code, coll_num, finish = card_id.split('_')
    suffix = "name=" + name + "&finish=" + finish + "&set_code=" + set_code
    # print(BASE_URL + "vendor-a/buylist?" + suffix)
    res_a = requests.get(BASE_URL + "vendor-a/buylist?" + suffix, headers = request_headers)
    res_b = requests.get(BASE_URL + "vendor-b/buylist?" + suffix, headers = request_headers)

    if res_a.status_code == 404 and res_b.status_code == 404:
        return (card_id, condition, qty_owned, None, None, vendor, None, 0)

    js_a = res_a.json()
    listings_a = js_a.get("listings", [])

    js_b = res_b.json()
    listings_b = js_b.get("listings", [])

    tot = 0
    max_offer = float('-inf')
    offer_a = None
    offer_b = None
    vendor = None
    if listings_a:
        for l in listings_a:
            if l["condition"] == condition:
                max_offer = l["offer"]
                vendor = "Vendor A"
                offer_a = l["offer"]

    if listings_b:
        for l in listings_b:
            if l["condition"] == condition:
                if l["offer"] > max_offer:
                    max_offer = l["offer"]
                    vendor = "Vendor B"
                    offer_b = l["offer"]

    tot = max_offer * int(qty_owned)

    return (card_id, condition, qty_owned, offer_a, offer_b, vendor, max_offer, tot)


def main():
    # This local example checks that your starter runs. No API request is made.
    example = json.loads('{"message": "Best Deal in Town starter is ready."}')
    offerless = []
    data = []
    with open("../collection.csv", newline='') as f:
        next(f)
        collection = csv.reader(f,)
        tot = 0
        for row in collection:
            card_id, condition, qty_owned, offer_a, offer_b, vendor, max_offer, part = process_card(row)
            if part == 0:
                offerless.append(card_id)
            tot += part
            curr = {}
            curr["card_id"], curr["condition"], curr["qty_owned"], curr["offer_a"], curr["offer_b"], curr["best_vendor"], curr["best_offer"] = card_id, condition, qty_owned, offer_a, offer_b, vendor, max_offer
            data.append(curr)

    with open("buylist.csv", 'w') as csvfile:
        fieldnames = ["card_id", "condition", "qty_owned", "offer_a", "offer_b", "best_vendor", "best_offer"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    
    print(tot)
    print(offerless)
    # print(collection)   

    
    print(example["message"])

    # Begin your solution here when your interviewer provides the task.


if __name__ == "__main__":
    main()
