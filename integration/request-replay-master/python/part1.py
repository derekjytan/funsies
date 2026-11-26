import json
import requests


def replay_log():
    with open('../requestlog-charges.json', 'r') as f:
        data = json.load(f)

        for i, d in enumerate(data):
            request = d['request']
            response_code = d['response']['code']
            host = request['headers']['Host']
            url = f"https://{host}{request['url']}"

            # Make the request
            if request['method'].upper() == 'POST':
                response = requests.post(url, headers=request['headers'], data=request.get('body', ''))
            elif request['method'].upper() == 'GET':
                response = requests.get(url, headers=request['headers'])
            else:
                print(f"Request {i}: unsupported method {request['method']}")
                continue

            if response.status_code == response_code:
                print(f"Request {i}: Expected (status {response.status_code})")
            else:
                print(f"Request {i}: Unexpected (expected {response_code}, got {response.status_code})")
if __name__ == "__main__":
    replay_log()
