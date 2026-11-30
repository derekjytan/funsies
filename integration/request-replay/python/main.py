import json
import requests

def get_id(response_body):
    data = json.loads(response_body)
    return data.get('id')

def extract_id(response_body):
    pass
def request():
    with open('../requestlog-customer-charges.json', 'r') as f:
        data = json.load(f)

        # Getting data from our json
        for i, d in enumerate(data):
            request = d['request']
            response_code = d['response']['code']
            host = request['headers']['Host']
            url = f"https://{host}{request['url']}"
            # https://api.stripe.com/v1/charges"
    

            # Make the request
            if request['method'].upper() == 'POST':
                response = requests.post(url, headers=request['headers'], data=request.get('body', ''))
            elif request['method'].upper() == 'GET':
                response = requests.get(url, headers=request['headers'])
            else:
                print("No request method")
                continue

            if response.status_code == response_code:
                print(f"Request {i}: Expected")
            else:
                print(f"Request {i}: Unexpected")
if __name__ == "__main__":
    request()