"""
Test script for the TRON Payment Terminal API
"""

import requests
import json

# Base URL of the API
BASE_URL = "http://localhost:8000"

def test_api():
    """Test all API endpoints"""
    
    # Test 1: Health check
    print("1. Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 2: Generate keypair
    print("2. Testing generateKeypair...")
    try:
        response = requests.get(f"{BASE_URL}/generateKeypair")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            keypair_response = response.json()
            generated_private_key = keypair_response["privateKey"]
            print(f"Generated keypair - Private Key: {generated_private_key}")
            print(f"Generated keypair - Address: {keypair_response['address']}")
        else:
            print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 3: Get address from private key (using a test key)
    print("3. Testing getAddressFromPrivateKey...")
    test_private_key = "e83baa3e684fd53e0e54fd6f183995a32b94433d5788fb4f44397b1706a038ae"
    try:
        response = requests.post(
            f"{BASE_URL}/getAddressFromPrivateKey",
            json={"privateKey": test_private_key}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        if response.status_code == 200:
            test_address = response.json()["address"]
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 4: Get balance (using the address from test 3)
    print("4. Testing getBalance...")
    try:
        if 'test_address' in locals():
            response = requests.post(
                f"{BASE_URL}/getBalance",
                json={"address": test_address}
            )
            print(f"Status: {response.status_code}")
            print(f"Response: {response.json()}")
        else:
            print("Skipped: No test address available")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 5: Get contract (active transaction)
    print("5. Testing getContract...")
    contract_address = "TBg8fwgRfHmSt9dhWjfRpBpfXy89YirPuX"
    try:
        response = requests.post(
            f"{BASE_URL}/getContract",
            json={"contractAddress": contract_address}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 6: Write contract (pays amount from active transaction - no amount needed)
    print("6. Testing writeContract (pays amount from active transaction)...")
    try:
        response = requests.post(
            f"{BASE_URL}/writeContract",
            json={
                "privateKey": test_private_key
            }
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("TRON Payment Terminal API Test")
    print("Make sure the API server is running on localhost:8000")
    print("="*50)
    test_api()
