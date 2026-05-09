import requests
import json

BASE_URL = "http://127.0.0.1:8000"
ADMIN_KEY = "admin_secret_token_123"

def test_flow():
    print("--- 1. Generando Licencia (Admin) ---")
    headers = {"x-api-key": ADMIN_KEY}
    payload = {
        "tenant_id": 1,
        "type": "Vitalicia",
        "expiration_date": None
    }
    r = requests.post(f"{BASE_URL}/admin/generate", headers=headers, json=payload)
    if r.status_code != 200:
        print(f"Error: {r.text}")
        return
    
    license_data = r.json()
    license_key = license_data["license_key"]
    print(f"Licencia generada: {license_key}")

    print("\n--- 2. Activando Licencia (Handshake) ---")
    hwid = "PC-MOCK-12345"
    payload = {
        "license_key": license_key,
        "hwid": hwid
    }
    r = requests.post(f"{BASE_URL}/activate", json=payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()['message']}")
    token = r.json().get("token")

    print("\n--- 3. Validando Licencia (Normal) ---")
    r = requests.post(f"{BASE_URL}/validate", json=payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()['message']}")

    print("\n--- 4. Intento de Fraude (HWID diferente) ---")
    payload_fraud = {
        "license_key": license_key,
        "hwid": "OTRO-PC-67890"
    }
    r = requests.post(f"{BASE_URL}/validate", json=payload_fraud)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()['detail']}")

if __name__ == "__main__":
    test_flow()
