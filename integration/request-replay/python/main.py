# Part 1: replay every logged request against api.stripe.com and check that the real
# status code matches the logged one.
#
# How: load the log, rebuild each request's full URL, send it exactly as logged, and
# compare only the status code (IDs and timestamps change on every run).
#
# Run from the project root (request-replay/), because that's where the debugger runs:
#   python python/part1.py
import json
import requests

# The log is a JSON list of {request, response} entries. The path is relative to the
# project root, because that's where the debugger runs from.
with open('requestlog-charges.json') as f:
    data = json.load(f)

# i = the entry number, so a failure says which request it was.
for i, d in enumerate(data):
    request = d['request']
    # The status code we got back when this request was first made.
    response_code = d['response']['code']

    # The log stores only the path (/v1/charges). The host is in the logged headers.
    url = f"https://{request['headers']['Host']}{request['url']}"

    # Replay it exactly. requests.request works for any method, so no if/elif on POST/GET.
    # The logged headers include the Authorization test key. The body is already
    # form-encoded text, so send it raw with data= (json= would re-encode it).
    # .get because GET requests have no body.
    response = requests.request(request['method'], url, headers=request['headers'],
                                data=request.get('body'))

    # Compare only the status code: IDs and timestamps differ on every run.
    # Print both codes so a mismatch shows what we got and what we expected.
    if response.status_code == response_code:
        print(f"Request {i}: Expected {response.status_code}")
    else:
        print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")

'''
part 2 
'''
# Part 2: replay requestlog-customer-charges.json, where later requests depend on IDs
# that earlier requests created.
#
# The problem (found with the debugger): request 0 creates a customer. In the log its ID is
# cus_7aOW..., but when WE replay it, Stripe gives us a NEW ID. Request 2 still sends the
# log's old cus_7aOW..., which doesn't exist on our account, so it fails. Requests 3-5 do
# the same with an old ch_ ID in their URLs.
#
# The fix: keep a map of file ID -> our ID.
#   - After each response: map the ID in the logged response to the ID in ours.
#   - Before each request: swap any mapped IDs in the URL and the body for ours.
# This works because the log is in order: an ID is always created before it's used.
#
# Run from the project root (request-replay/): python python/part2.py

# Pull the "id" out of a JSON response body. The debugger showed that later requests
# reuse IDs from earlier responses. .get returns None instead of crashing when a body has
# no id (error bodies don't).
def get_id(body):
    return json.loads(body).get('id')


# Replace every file ID we've mapped with the ID we actually got. The IDs appear as
# plain substrings (customer=cus_..., /charges/ch_.../refunds), so a string replace covers
# both the URL and the body.
def swap_ids(text, id_map):
    for file_id, our_id in id_map.items():
        text = text.replace(file_id, our_id)
    return text


# The file the interviewer asked us to run. The same code still works on
# requestlog-charges.json, because it has nothing to swap.
with open('requestlog-customer-charges.json') as f:
    data = json.load(f)

# file ID -> our ID, filled in as we go.
id_map = {}

# i = the entry number, so a failure says which request it was.
for i, d in enumerate(data):
    request = d['request']
    response_code = d['response']['code']

    # Before sending: swap IDs in the URL path (requests 3-5 had the old ch_ ID in the URL).
    url = f"https://{request['headers']['Host']}{swap_ids(request['url'], id_map)}"
    # And in the body (request 2 had the old cus_ ID in the body).
    body = swap_ids(request.get('body'), id_map)

    # Send the SWAPPED body. Writing data=request.get('body') here is the easy slip: body
    # is computed but never used, and request 2 still fails.
    response = requests.request(request['method'], url, headers=request['headers'],
                                data=body)

    # After sending: remember which ID the log got back and which ID we got for the same
    # request, so later requests can be rewritten. Only map when both exist: a failed
    # request returns an error body with no id.
    file_id = get_id(d['response']['body'])
    our_id = get_id(response.text)
    if file_id and our_id:
        id_map[file_id] = our_id

    # Compare only the status code: IDs and timestamps differ on every run.
    if response.status_code == response_code:
        print(f"Request {i}: Expected {response.status_code}")
    else:
        print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")
