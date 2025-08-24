"""
Test script for the Stellar Payment Terminal API
"""

import requests
import json

# Base URL of the API
BASE_URL = "http://localhost:8001"

# Test private key (provided by user)
TEST_PRIVATE_KEY = "SDGHIAKCD6DYNIJIYR3RBPSDPCSK3X3KNAPTSKUBYL5F2F2CYTNWWONL"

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
            test_private_key = keypair_response["privateKey"]
            print(f"Generated keypair - Secret: {test_private_key}")
        else:
            print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 3: Get address from private key (using fixed test key)
    print("3. Testing getAddressFromPrivateKey...")
    print(f"Using test private key: {TEST_PRIVATE_KEY}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/getAddressFromPrivateKey",
            json={"privateKey": TEST_PRIVATE_KEY}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        if response.status_code == 200:
            test_address = response.json()["address"]
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 4: Get balance (using the fixed test private key)
    print("4. Testing getBalance...")
    try:
        response = requests.post(
            f"{BASE_URL}/getBalance",
            json={"privateKey": TEST_PRIVATE_KEY}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "="*50 + "\n")
    
    # Test 5: Get contract (real blockchain call - may fail)
    print("5. Testing getContract (real blockchain call - may fail)...")
    contract_address = "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"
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
    
    # Test 6: Write contract (using fixed test private key)
    print("6. Testing writeContract (real blockchain transaction - may fail)...")
    try:
        response = requests.post(
            f"{BASE_URL}/writeContract",
            json={"privateKey": TEST_PRIVATE_KEY}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("Stellar Payment Terminal API Test")
    print("Make sure the API server is running on localhost:8001")
    print("="*50)
    test_api()
