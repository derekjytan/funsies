#!/usr/bin/env python3

import json
import time
import requests

# See ../1-json-primer.md for an explanation
# json_text = '{"foo": {"bar": [{"paint": "red"}, {"paint": "green"}, {"paint": "blue"}]}}'
# data = json.loads(json_text)

# demo_letter = data["foo"]["bar"][1]["paint"]
# print(demo_letter)  # "green"

# data["foo"]["quux"] = {"stuff": "nonsense", "nums": [2.718, 3.142]}

# result = json.dumps(data, indent=4)
# print(result)

# result2 = requests.get("https://httpbin.org/get")
# print(result2.text)

# result3 = requests.post("https://httpbin.org/post", data={"key": "value"})
# print(result3.text)

# part 1 
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

total = 0
for payment in data:
    total += payment["amt"]
print(total)

# part 2 (a)
# clearing file = list of successful payments Stripe sends its bank partner so the bank pays Stripe
# problem: turn the payment intents JSON into a clearing file
# todo: print one row per payment: ARN,timestamp,amount,currency
#   ARN       = 22 digits, any unique number we pick (here: 0, 1, 2...)
#   timestamp = 20 digits, current time in milliseconds
#   amount    = 10 digits, the "amt" field (in cents)
#   currency  = "usd" as-is; merchant is dropped
#   numbers are zero-padded to fixed width, e.g. 2732 -> 0000002732
#
# look up what unit timestamp returns 
# make sure to google how to pad number with leading zeros in python
timestamp = int(time.time() * 1000)
rows= []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
clearing_file = "\n".join(rows)
print(clearing_file)

# part 2 (b)
# problem: instead of pasting into the web UI, send the clearing files to the server from code
# todo: for each of the 10 fixture files, build its clearing file and POST it
#   1. POST /create_api_key -> get a key; send it as "Authorization: Bearer <key>"
#   2. POST /submit_clearing_file with the text in the "clearing_file_contents" form field
#   3. expect 200 "success" back for each file
#   all files under one key = one session, so ARNs must be unique across files (don't restart at 0)
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
# when we do this api key, lets just have it without .text and print it 
# then we can add the .text
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# how: one loop over the 10 fixture files. for each file we open the JSON,
# turn every payment into a fixed-width row (same format as 2 (a)), join the rows
# with "\n", and POST that text to /submit_clearing_file using our API key.
# arn lives outside the loop so it keeps counting 0,1,2... across all files

arn = 0  # shared across all files so every ARN is unique in this session

for i in range(1, 11):  # fixture files 01..10
    # load this file's payment intents
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        data = json.load(f)

    # build the clearing file, same as 2 (a) but arn keeps counting up
    timestamp = int(time.time() * 1000)
    rows = []
    for payment in data:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        # next payment gets the next ARN, so every ARN is unique
        arn += 1

    # submit it; expect "200 success"
    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(rows)})
    print(f"file {i:02d}: {response.status_code} {response.text}")

# part 3 (b)
# new API key = fresh session, so part 2's submissions don't get mixed in
api_key = requests.post(f"{BASE}/create_api_key").text
print("what is this api key", api_key)
headers = {"Authorization": f"Bearer {api_key}"}

# step 1: submit each file, then check bank transactions
submitted = []  # one entry per clearing file, in order: its ARNs and total amount
arn = 0
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        payments = json.load(f)

    timestamp = int(time.time() * 1000)
    rows = []
    arns = []
    total = 0
    for payment in payments:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        arns.append(arn)
        total += payment["amt"]
        arn += 1

    requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                  data={"clearing_file_contents": "\n".join(rows)})
    submitted.append({"arns": arns, "amount": total})

    response = requests.get(f"{BASE}/get_bank_account_transactions", headers=headers)
    transactions = response.text.split()  # each line: id,timestamp,amount,currency
    print(f"file {i:02d} submitted, bank transactions so far: {len(transactions)}")

# step 2: match each bank transaction to the consecutive files that add up to its amount
settled = {}  # arn -> bank transaction id
file_index = 0
for transaction in transactions:
    transaction_id, _, amount, _ = transaction.split(",")
    remaining = int(amount)
    while remaining > 0:
        file = submitted[file_index]
        for arn in file["arns"]:
            settled[arn] = transaction_id
        remaining -= file["amount"]
        file_index += 1

report = []
for file in submitted:
    for arn in file["arns"]:
        if arn in settled:
            report.append(f"{arn:022d},SETTLED,{settled[arn]}")
        else:
            report.append(f"{arn:022d},PENDING,00000000")
report = "\n".join(report)

# step 3: validate the report against the server's version
response = requests.post(f"{BASE}/validate_reconciliation_report", headers=headers,
                         data={"reconciliation_report_contents": report})
print(response.status_code, response.text)

# part 4
# problem: some payments get disputed (customer charges back). the bank then pays us LESS:
#   each bank transaction = (files it settles) - (disputes deducted from it)
#   a dispute can be deducted from a LATER transaction than the one that settled the payment
# todo: report disputed payments as DISPUTE, with the transaction that ORIGINALLY settled them
# how: same as part 3, but
#   1. submit with allow_disputes=true
#   2. GET /get_disputes -> rows of: bank_txn_id,ARN,amount,currency
#   3. add each dispute's amount back onto the transaction it was deducted from,
#      so transaction amounts equal file totals again and part 3's matching works unchanged
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# step 1: submit each file (with disputes on), remembering its ARNs and total
submitted = []
arn = 0
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        payments = json.load(f)

    timestamp = int(time.time() * 1000)
    rows = []
    arns = []
    total = 0
    for payment in payments:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        arns.append(arn)
        total += payment["amt"]
        arn += 1

    requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                  data={"clearing_file_contents": "\n".join(rows), "allow_disputes": "true"})
    submitted.append({"arns": arns, "amount": total})

transactions = requests.get(f"{BASE}/get_bank_account_transactions", headers=headers).text.split()
disputes = requests.get(f"{BASE}/get_disputes", headers=headers).text.split()

# step 2: total disputed per bank transaction, and which ARNs were disputed
deducted = {}  # bank transaction id -> total disputed amount taken out of it
disputed = set()  # ARNs that were disputed
for dispute in disputes:
    transaction_id, dispute_arn, amount, _ = dispute.split(",")
    deducted[transaction_id] = deducted.get(transaction_id, 0) + int(amount)
    disputed.add(int(dispute_arn))

# step 3: same matching as part 3, but add the disputes back onto each transaction first
settled = {}  # arn -> bank transaction id that settled it
file_index = 0
for transaction in transactions:
    transaction_id, _, amount, _ = transaction.split(",")
    remaining = int(amount) + deducted.get(transaction_id, 0)
    while remaining > 0:
        file = submitted[file_index]
        for arn in file["arns"]:
            settled[arn] = transaction_id
        remaining -= file["amount"]
        file_index += 1

# step 4: build the report; DISPUTE uses the ORIGINAL settling transaction, not the deducting one
report = []
for file in submitted:
    for arn in file["arns"]:
        if arn in disputed:
            report.append(f"{arn:022d},DISPUTE,{settled.get(arn, '00000000')}")
        elif arn in settled:
            report.append(f"{arn:022d},SETTLED,{settled[arn]}")
        else:
            report.append(f"{arn:022d},PENDING,00000000")
report = "\n".join(report)

response = requests.post(f"{BASE}/validate_reconciliation_report", headers=headers,
                         data={"reconciliation_report_contents": report})
print("part 4:", response.status_code, response.text)
