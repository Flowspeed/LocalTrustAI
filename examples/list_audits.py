import requests
import json

API = "http://127.0.0.1:8000"
API_KEY = "dev-localtrust-key"

def main():
    print("Fetching audit log...")
    response = requests.get(
        f"{API}/audits?limit=5",
        headers={"X-API-Key": API_KEY}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"Found {len(data['items'])} audit events.")
        print(json.dumps(data, indent=2))
    else:
        print("Error:", response.status_code)
        print(response.text)

if __name__ == "__main__":
    main()
