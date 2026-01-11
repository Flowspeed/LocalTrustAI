import requests
import json

API = "http://127.0.0.1:8000"
API_KEY = "dev-localtrust-key"

def main():
    # Use the model we just registered
    model_name = "credit-mini"
    model_version = "v1"
    
    payload = {
        "input": {
            "age": 33, 
            "income": 2100, 
            "is_student": 1
        }
    }

    print(f"Sending inference request to {model_name}/{model_version}...")
    headers = {
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{API}/infer/{model_name}/{model_version}",
        headers=headers,
        json=payload
    )
    
    if response.status_code == 200:
        print("Success!")
        print(json.dumps(response.json(), indent=2))
    else:
        print("Error:", response.status_code)
        print(response.text)

if __name__ == "__main__":
    main()
