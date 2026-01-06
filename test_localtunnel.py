import requests

# Test LocalTunnel webhook
url = "https://poor-buckets-matter.loca.lt/webhook"

# Test data
payload = {
    "object": "whatsapp_business_account",
    "entry": [{
        "changes": [{
            "value": {
                "messages": [{
                    "from": "919876543210",
                    "text": {"body": "Test via LocalTunnel"},
                    "type": "text"
                }]
            }
        }]
    }]
}

print(f"Testing LocalTunnel: {url}")
try:
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
