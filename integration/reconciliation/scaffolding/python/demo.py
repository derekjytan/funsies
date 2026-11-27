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
# look up what unit timestamp returns 
# make sure to google how to pad number with leading zeros python
timestamp = int(time.time() * 1000)
lines = []
for arn, payment in enumerate(data):
    lines.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
clearing_file = "\n".join(lines)
print(clearing_file)

# part 2 (b)
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
api_key = requests.post(f"{BASE}/create_api_key").text.strip()
headers = {"Authorization": f"Bearer {api_key}"}

arn = 0  # shared across all files so every ARN is unique in this session
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        payments = json.load(f)

    timestamp = int(time.time() * 1000)
    lines = []
    for payment in payments:
        lines.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        arn += 1

    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(lines)})
    print(f"file {i:02d}: {response.status_code} {response.text}")


# part 3 (a)

# part 3 (b)
# new API key = fresh session, so part 2's submissions don't get mixed in
api_key = requests.post(f"{BASE}/create_api_key").text.strip()
headers = {"Authorization": f"Bearer {api_key}"}

# step 1: submit each file, then check bank transactions
submitted = []  # one entry per clearing file, in order: its ARNs and total amount
arn = 0
for i in range(1, 11):
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        payments = json.load(f)

    timestamp = int(time.time() * 1000)
    lines = []
    arns = []
    total = 0
    for payment in payments:
        lines.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        arns.append(arn)
        total += payment["amt"]
        arn += 1

    requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                  data={"clearing_file_contents": "\n".join(lines)})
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
