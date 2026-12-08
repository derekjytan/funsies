# Part 1: Replay each logged request to api.stripe.com and check that the real
# status code matches the logged one. We compare only status codes because IDs
# and timestamps change on every call.
#
# Why this fails on requestlog-customer-charges.json:
#   Each request is sent exactly as it was logged. That file has requests that
#   depend on earlier ones. Request 0 creates a customer, and request 2 charges
#   "customer=cus_7aOW..." (the OLD ID from the log). When we replay request 0,
#   Stripe makes a NEW customer with a NEW ID, so the old ID doesn't exist on
#   our account. The same goes for ch_27U5sc... in the URLs of requests 3-5.
#   Those requests get 4xx back instead of the logged 200.
import json
import requests

# i = 2 sends cus_7aOWdO54yUSmHn0... -> no such customer 
# request 0 response -> id: cus_7aOWdO54yUSmHn0
# request 2 request body -> customer=cus_7aOWdO54yUSmHn0

# so what happened
# requests 0's response created the id 
# and then request 2 uses this id
# so we have request 2 depending on the customer that request 0 created

# so what does request 0 return 
# edit breakpoint to i == 0
# in watch we should do 
# response.json()['id'] to get the id from the real response
# json.loads(d['response']['body'])['id']

# so replay created a new customer with a different id for request 0 
# the second request still logs the old id which doesn't exist on the account

# simpler:
# request 2 sends the customer id from the FILE (cus_7aOW...)
#    but when WE sent request 0, Stripe gave us a DIFFERENT id (cus_Ab12...)
#    so the file's id doesn't exist for us

# fix:
# request 2 sends a different customer id 
# but when we send request 0, we have a different id
# so before we send in request 2, we need to swap that id with ours

# we also already have both the ids
# response_code = d['response']['code'] gives us the files id
# response.text gives us our id

# so we can have a dictionary
# after each response we map the files id to ours 
# before each request we replace the files id in the body of the url with our id

# def get_id(body):
#     # get the "id" out of the JSON response body 
#     return json.loads(body).get('id')

# def swap_ids(text, id_map):
#     # swap the file id with our id
#     for file_id, our_id in id_map.items():
#         text = text.replace(file_id, our_id)
#     return text

# # with open('../requestlog-charges.json') as f:
# with open('/Users/derbear/Documents/Documents/stripe/integration/request-replay/requestlog-customer-charges.json') as f:
#     data = json.load(f)

#     for i, d in enumerate(data):
#         request = d['request']
#         response_code = d['response']['code']
#         host = request['headers']['Host']
#         url = f"https://{host}{request['url']}"

#         # make the request
#         response = requests.request(request['method'], url, headers=request['headers'], data=request.get('body'))
#         if response.status_code == response_code:
#             print(f"Request {i}: Expected {response.status_code}")
#         else:
#             print(f"Request {i}: Unexpected {response.status_code}, expected {response_code}")


def replay_log():
    with open('../requestlog-customer-charges.json') as f:
        data = json.load(f)

        for i, d in enumerate(data):
            request = d['request']
            response_code = d['response']['code']
            host = request['headers']['Host']
            url = f"https://{host}{request['url']}"

            # Make the request
            response = requests.request(request['method'], url, headers=request['headers'], data=request.get('body', ''))

            if response.status_code == response_code:
                print(f"Request {i}: Expected (status {response.status_code})")
            else:
                print(f"Request {i}: Unexpected (expected {response_code}, got {response.status_code})")

if __name__ == "__main__":
    replay_log()
