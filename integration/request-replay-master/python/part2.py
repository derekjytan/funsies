import json
import requests


def get_id(response_body):
    try:
        return json.loads(response_body).get('id')
    except (ValueError, AttributeError):
        return None


def replace_ids(text, id_map):
    # Swap every old (logged) ID for the new one we got back when replaying
    for old_id, new_id in id_map.items():
        text = text.replace(old_id, new_id)
    return text


def replay_log():
    with open('../requestlog-customer-charges.json', 'r') as f:
        data = json.load(f)

        id_map = {}  # logged ID -> real ID from our replay

        for i, d in enumerate(data):
            request = d['request']
            response_code = d['response']['code']
            host = request['headers']['Host']
            url = f"https://{host}{replace_ids(request['url'], id_map)}"
            body = replace_ids(request.get('body', ''), id_map)

            # Make the request
            if request['method'].upper() == 'POST':
                response = requests.post(url, headers=request['headers'], data=body)
            elif request['method'].upper() == 'GET':
                response = requests.get(url, headers=request['headers'])
            else:
                print(f"Request {i}: unsupported method {request['method']}")
                continue

            # Remember which new ID replaced the logged one
            old_id = get_id(d['response']['body'])
            new_id = get_id(response.text)
            if old_id and new_id:
                id_map[old_id] = new_id

            if response.status_code == response_code:
                print(f"Request {i}: Expected (status {response.status_code})")
            else:
                print(f"Request {i}: Unexpected (expected {response_code}, got {response.status_code})")


if __name__ == "__main__":
    replay_log()
