#!/usr/bin/env python3
"""
Request Replay Tool - Step 1
Replay requests from requestlog-charges.json and check status codes.
"""

import json
import re
from pathlib import Path
import requests

def part1():
    url = '../requestlog-charges.json'
    with open(url, 'r') as f:
        data = json.load(f)

    for i, d in enumerate(data):
        request = d['request']
        response_code = d['response']['code']

        host = request['headers']['Host']
        url = f"https://{host}{request['url']}"

        # Make the request
        if request['method'].upper() == 'GET':
            response = requests.get(url, headers=request['headers'])
        elif request['method'].upper() == 'POST':
            response = requests.post(url, headers=request['headers'], data=request.get('body', ''))
        else:
            print(f"Request {i}: Unsupported method {request['method']}")
            continue

        # Compare the response code
        print(f"Response code is: {response.status_code}")
        if response.status_code == response_code:
            print(f"Request {i}: Expected")
        else:
            print(f"Request {i}: Unexpected")
            print(f"  Expected: {response_code}, Actually: {response.status_code}")

def get_ids(response_body):
    ids = {}
    try:
        data = json.loads(response_body)
        if 'id' in data and data.get('object') == 'customer':
            ids['customer'] = data['id']
        elif 'customer' in data and data['customer']:
            ids['customer'] = data['customer']
        
        # Extract charge ID
        if 'id' in data and data.get('object') == 'charge':
            ids['charge'] = data['id']
        elif 'charge' in data and data['charge']:
            ids['charge'] = data['charge']

        if 'id' in data and data.get('object') == 'refund':
            ids['refund'] = data['id']

    except json.JSONDecodeError:
        pass
    return ids

def replace_ids(text, id_mapping):
    """Replace ID patterns in a string with actual IDs from the mapping."""
    result = text
    
    if 'customer' in id_mapping:
        result = re.sub(r'cus_[a-zA-Z0-9]+', id_mapping['customer'], result)
    
    if 'charge' in id_mapping:
        result = re.sub(r'ch_[a-zA-Z0-9]+', id_mapping['charge'], result)
    
    if 'refund' in id_mapping:
        result = re.sub(r're_[a-zA-Z0-9]+', id_mapping['refund'], result)
    
    return result

def part2():
    """Step 2: Replay requests with ID replacement from responses."""
    print("\n=== Step 2: Replaying requestlog-customer-charges.json ===\n")
    
    url = '../requestlog-customer-charges.json'
    with open(url, 'r') as f:
        data = json.load(f)
    
    id_mapping = {}  # Track IDs from responses
    charge_ids = []  # Track charge IDs in order (first one is used by requests 4+)
    
    for i, d in enumerate(data, 1):
        request = d['request']
        response_code = d['response']['code']
        
        # Replace IDs in URL and body
        url = request['url']
        body = request.get('body', '')
        
        # For charge IDs in URLs (like /charges/ch_xxx/refunds), use the first charge ID
        temp_mapping = id_mapping.copy()
        if charge_ids and '/charges/' in url and 'ch_' in url:
            temp_mapping['charge'] = charge_ids[0]
        
        url = replace_ids(url, temp_mapping)
        body = replace_ids(body, temp_mapping)
        
        # Build full URL
        host = request['headers']['Host']
        full_url = f"https://{host}{url}"
        
        # Make the request
        if request['method'].upper() == 'GET':
            response = requests.get(full_url, headers=request['headers'])
        elif request['method'].upper() == 'POST':
            response = requests.post(full_url, headers=request['headers'], data=body if body else None)
        else:
            print(f"Request {i}: Unsupported method {request['method']}")
            continue
        
        # Extract IDs from response and update mapping
        if response.text:
            new_ids = get_ids(response.text)
            if 'charge' in new_ids:
                charge_ids.append(new_ids['charge'])
            id_mapping.update(new_ids)
        
        # Compare status codes
        print(f"Response code is: {response.status_code}")
        if response.status_code == response_code:
            print(f"Request {i}: Expected")
        else:
            print(f"Request {i}: Unexpected")
            print(f"  Expected: {response_code}, Actually: {response.status_code}")

if __name__ == "__main__":
    part1()
    part2()



