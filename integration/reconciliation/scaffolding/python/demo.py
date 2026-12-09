#!/usr/bin/env python3
# Reconciliation, Parts 1-4 in one run.
#
#   Part 1: sum the payment amounts in one fixture file.
#   Part 2(a): turn a fixture file into a fixed-width clearing file (ARN,timestamp,amount,currency).
#   Part 2(b): submit all 10 clearing files to the server with an API key.
#   Part 3: match each bank transaction to the consecutive whole files it settles, then
#           report every ARN as SETTLED (with its transaction id) or PENDING.
#   Part 4: disputes are deducted from bank transactions. Add them back so Part 3's matching
#           still works, and report disputed ARNs as DISPUTE with the ORIGINAL settling transaction.
#
# Run from scaffolding/python (the data paths are ../../part1/...): python demo.py
# Expected last line: part 4: 200 ... rows are correct
import json
import time
import requests

# Part 1: sum the amounts.
# Run from scaffolding/python, so the data is two folders up.
with open("../../part1/payment_intent_fixture_01.json") as f:
    data = json.load(f)

# Each entry is {"merchant", "amt", "currency"}. The field is "amt", not "amount":
# you only learn that by opening the file.
total = 0
for payment in data:
    total += payment["amt"]
print(total)


# Part 2(a): print the clearing file.
# The doc wants the timestamp in MILLISECONDS. time.time() returns SECONDS as
# a float, so multiply by 1000 and take the int (the "d" format below needs an int).
timestamp = int(time.time() * 1000)

# One fixed-width line per payment: ARN 22 digits, timestamp 20, amount 10, currency.
# f"{x:022d}" zero-pads to the width (checked in the REPL). enumerate gives 0, 1, 2...
# as unique ARNs (the hint: any unique number). merchant has no column, so it's dropped.
rows = []
for arn, payment in enumerate(data):
    rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")

# One row per line. Paste the output into the web UI (GET /) to check it says success.
clearing_file = "\n".join(rows)
print(clearing_file)


# Parts 2(b)-4: submit all 10 files.
# The base URL is from the Part 2 issue. A NEW API key each run = a fresh session (the
# hint), so earlier runs' submissions don't get mixed into this reconciliation.
# The key comes back as plain text, so .text (not .json()).
BASE = "https://reconciliation-uw5gplbdim.stripesandbox.com"
api_key = requests.post(f"{BASE}/create_api_key").text
headers = {"Authorization": f"Bearer {api_key}"}

# The bank settles WHOLE files (the hint), so remember each file's ARNs and total,
# in submission order. Part 3's matching walks this list.
submitted = []
# ARNs must be unique across all files, so arn lives outside the file loop.
arn = 0
for i in range(1, 11):
    # Fixture files are numbered 01..10, so :02d pads the number.
    with open(f"../../part1/payment_intent_fixture_{i:02d}.json") as f:
        data = json.load(f)

    # Same row format as Part 2(a).
    timestamp = int(time.time() * 1000)
    rows = []
    # This file's ARNs and total. file_total (not total) so Part 1's total isn't overwritten.
    arns = []
    file_total = 0
    for payment in data:
        rows.append(f"{arn:022d},{timestamp:020d},{payment['amt']:010d},{payment['currency']}")
        # Record each payment's ARN and add its amount to the file total.
        arns.append(arn)
        file_total += payment["amt"]
        arn += 1

    # Submit the file as a form field. "allow_disputes": "true" is Part 4: the issue says
    # to turn disputes on with this field (Parts 2-3 work without it).
    response = requests.post(f"{BASE}/submit_clearing_file", headers=headers,
                             data={"clearing_file_contents": "\n".join(rows), "allow_disputes": "true"})
    # Remember this file, in order.
    submitted.append({"arns": arns, "amount": file_total})
    print(f"file {i:02d}: {response.status_code} {response.text}")

# Part 3: match bank transactions to files.
# Fetch the transactions ONCE, after every file is submitted (not inside the loop). They're
# plain-text lines (id,timestamp,amount,currency), so .text.split() gives one string per line.
transactions = requests.get(f"{BASE}/get_bank_account_transactions", headers=headers).text.split()

# Part 4: disputes. Running Part 3 unchanged printed a NEGATIVE leftover per
# transaction: the bank now pays LESS, because disputes are deducted. GET /get_disputes
# lines are: transaction it was deducted from, ARN, amount, currency. The disputes on
# E5F940E2 summed to exactly its leftover, so: transaction amount + its disputes = file totals.
disputes = requests.get(f"{BASE}/get_disputes", headers=headers).text.split()

# Total the disputed amount per transaction (to add back), and remember which ARNs
# were disputed (for the report). int(dispute_arn): it's zero-padded text, our ARNs are ints.
deducted = {}
disputed = set()
for dispute in disputes:
    transaction_id, dispute_arn, amount, _ = dispute.split(",")
    deducted[transaction_id] = deducted.get(transaction_id, 0) + int(amount)
    disputed.add(int(dispute_arn))

# The hint says one transaction = one or more CONSECUTIVE whole files, and its amount
# = the sum of those files' totals (checked by hand: transaction 1 = files 1 + 2 + 3). So
# walk the files in order: each transaction takes files until its amount is used up.
# file_index only moves forward, because files settle in order.
settled = {}
file_index = 0
for transaction in transactions:
    transaction_id, _, amount, _ = transaction.split(",")
    # Add this transaction's disputes back (Part 4). That restores "amount = sum of whole
    # files", so the same walk works. With no disputes it adds 0, which is Part 3 exactly.
    remaining = int(amount) + deducted.get(transaction_id, 0)
    while remaining > 0:
        file = submitted[file_index]
        for file_arn in file["arns"]:
            settled[file_arn] = transaction_id
        remaining -= file["amount"]
        file_index += 1

# One report row per ARN. Settled -> its transaction id. Not settled yet -> PENDING
# with all zeroes (the doc, Reconciliation Report Format, column 3: "all zeroes", 8 bytes).
report = []
for file in submitted:
    for file_arn in file["arns"]:
        # Disputed ARNs come first, reported with the transaction that ORIGINALLY settled
        # them. The validator expected E5F940E2 for ARN 0, not CF333BC5, the transaction the
        # dispute was deducted from. settled[] already holds the original, because the walk
        # assigns by file. .get: a payment disputed before it settled has no transaction yet.
        if file_arn in disputed:
            report.append(f"{file_arn:022d},DISPUTE,{settled.get(file_arn, '00000000')}")
        # elif, not if, so a disputed ARN isn't also reported as SETTLED.
        elif file_arn in settled:
            report.append(f"{file_arn:022d},SETTLED,{settled[file_arn]}")
        else:
            report.append(f"{file_arn:022d},PENDING,00000000")

# The server checks every row and says which ones are wrong.
response = requests.post(f"{BASE}/validate_reconciliation_report", headers=headers,
                         data={"reconciliation_report_contents": "\n".join(report)})
print("part 4:", response.status_code, response.text)
