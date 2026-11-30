# Part 2: Same replay as Part 1, but the requests depend on each other.
#
# Problem: Part 1 sends the logged IDs (cus_..., ch_..., re_...) unchanged. Those
# IDs belonged to the original run. Replaying a "create" request gives us a
# NEW ID, so later requests that still use the OLD ID come back 4xx.
#
# Fix: keep a map of logged ID -> real ID.
#   - After each response, record old ID (logged body) -> new ID (real body).
#   - Before each request, swap any old IDs in the URL and body for the new ones.
#   This works because the log is in order: an ID is created before it's used.

import json
import requests

def get_id(body):
    # get the "id" out of the JSON response body 
    return json.loads(body).get('id')

def swap_ids(text, id_map):
    # swap the file id with our id
    for file_id, our_id in id_map.items():
        text = text.replace(file_id, our_id)
    return text

# with open('../requestlog-charges.json') as f:
with open('/Users/derbear/Documents/Documents/stripe/integration/request-replay/requestlog-customer-charges.json') as f:
    data = json.load(f)

id_map = {}

for i, d in enumerate(data):
    request = d['request']
    response_code = d['response']['code']
    host = request['headers']['Host']

    # before make request
    url = f"https://{host}{swap_ids(request['url'], id_map)}"
    body = swap_ids(request.get('body'), id_map)

    # make the request
    response = requests.request(request['method'], url, headers=request['headers'], data=body)
    
    # after the request
    file_id = get_id(d['response']['body'])
    our_id = get_id(response.text)
    if file_id and our_id:
        id_map[file_id] = our_id
    
    if response.status_code == response_code:
        print(f"Request {i}: Expected {response.status_code}")
    else:
        print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")

