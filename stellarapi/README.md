# Stellar Payment Terminal API

A FastAPI-based API for interacting with the Stellar Payment Terminal smart contract on the Stellar testnet.

## ⚠️ Current Status
This implementation provides a **working base structure** with actual Soroban contract call attempts. The API successfully:
- ✅ Connects to Stellar testnet
- ✅ Creates and signs transactions  
- ✅ Calls contract simulation functions
- ⚠️ **Needs XDR result parsing** for complete contract data extraction

The contract calls are being made but require proper XDR parsing to extract the structured transaction data.

## Contract Information
- **Contract Address**: `CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG`
- **Network**: Stellar Testnet
- **Purpose**: Payment terminal for processing XLM and Stellar asset payments

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the API server:
```bash
python app.py
```

The API will be available at `http://localhost:8001`

## API Endpoints

### 1. Get Address from Private Key
**POST** `/getAddressFromPrivateKey`

Converts a private key to a Stellar address.

**Request Body:**
```json
{
    "privateKey": "SALAELVPF6FUCRZY75QLTLJUFKGBZTM7QR3BBBJ2L3PWXJ7XKFHJ4YQEJ"
}
```

**Response:**
```json
{
    "address": "GXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8001/getAddressFromPrivateKey" \
     -H "Content-Type: application/json" \
     -d '{"privateKey": "SALAELVPF6FUCRZY75QLTLJUFKGBZTM7QR3BBBJ2L3PWXJ7XKFHJ4YQEJ"}'
```

### 2. Get Balance
**POST** `/getBalance`

Gets the XLM balance for a given address.

**Request Body:**
```json
{
    "address": "GXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
}
```

**Response:**
```json
{
    "decimals": 7,
    "balance": "10000000",
    "symbol": "XLM"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8001/getBalance" \
     -H "Content-Type: application/json" \
     -d '{"address": "GXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"}'
```

### 3. Get Contract (Active Transaction)
**POST** `/getContract`

Retrieves the current active transaction from the payment terminal contract.

**Request Body:**
```json
{
    "contractAddress": "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"
}
```

**Response:**
```json
{
    "id": 1,
    "amount": "10000000",
    "payer": "GXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
    "paid": false,
    "timestamp": 1692825600,
    "description": "Payment for service",
    "cancelled": false,
    "merchant_name": "Test Merchant",
    "merchant_location": "Online",
    "itemized_list": "Item 1, Item 2",
    "requested_token_contract": "CXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8001/getContract" \
     -H "Content-Type: application/json" \
     -d '{"contractAddress": "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"}'
```

### 4. Write Contract (Pay Active Transaction)
**POST** `/writeContract`

Pays the currently active transaction using the `pay_active_transaction` function.

**Request Body:**
```json
{
    "privateKey": "SALAELVPF6FUCRZY75QLTLJUFKGBZTM7QR3BBBJ2L3PWXJ7XKFHJ4YQEJ"
}
```

**Parameters:**
- `privateKey`: Your Stellar secret key (required)

**Response:**
```json
{
    "txHash": "transaction_hash_here"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8001/writeContract" \
     -H "Content-Type: application/json" \
     -d '{
         "privateKey": "SALAELVPF6FUCRZY75QLTLJUFKGBZTM7QR3BBBJ2L3PWXJ7XKFHJ4YQEJ"
     }'
```

### 5. Health Check
**GET** `/health`

Simple health check endpoint.

**Response:**
```json
{
    "status": "healthy",
    "network": "Testnet"
}
```

## Important Notes

1. **Security Warning**: This API expects private keys to be sent with requests. In production, implement proper authentication and never expose private keys.

2. **Stellar Testnet**: This API is configured for the Stellar testnet. You can get test XLM from the [Stellar Laboratory](https://laboratory.stellar.org/#account-creator?network=test).

3. **Amount Format**: All amounts are in stroops (the smallest unit of XLM). 1 XLM = 10,000,000 stroops.

4. **Token Payments**: For Stellar asset payments, the contract handles the token transfer automatically once the transaction is authorized.

5. **Authorization**: Stellar requires explicit authorization for operations. The payer must sign the transaction to authorize token transfers.

## Stellar-Specific Features

- **Soroban Smart Contracts**: Uses Stellar's Soroban smart contract platform
- **Native XLM and Assets**: Supports both native XLM and issued assets
- **Authorization Model**: Uses Stellar's built-in authorization system
- **Testnet Integration**: Full testnet support for development

## Error Handling

The API returns standard HTTP status codes:
- `200`: Success
- `400`: Bad Request (invalid input)
- `500`: Internal Server Error

Error responses include a detail message:
```json
{
    "detail": "Error description here"
}
```

## API Documentation

Once the server is running, you can access the interactive API documentation at:
- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`

## Development Notes

This API is built for the Stellar testnet and requires:
- Stellar SDK for Python
- Access to Horizon (Stellar API) and Soroban RPC servers
- Valid Stellar testnet accounts with XLM for testing

For production use, update the network configuration to point to mainnet servers.
