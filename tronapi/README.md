# TRON Payment Terminal API

A FastAPI-based API for interacting with the TRON Payment Terminal smart contract on the NILE testnet.

## Contract Information
- **Contract Address**: `TBg8fwgRfHmSt9dhWjfRpBpfXy89YirPuX`
- **Network**: TRON NILE Testnet
- **Purpose**: Payment terminal for processing TRX and TRC-20 token payments

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the API server:
```bash
python app.py
```

The API will be available at `http://localhost:8000`

## API Endpoints

### 1. Get Address from Private Key
**POST** `/getAddressFromPrivateKey`

Converts a private key to a TRON address.

**Request Body:**
```json
{
    "privateKey": "your_private_key_hex"
}
```

**Response:**
```json
{
    "address": "TRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/getAddressFromPrivateKey" \
     -H "Content-Type: application/json" \
     -d '{"privateKey": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}'
```

### 2. Get Balance
**POST** `/getBalance`

Gets the TRX balance for a given address.

**Request Body:**
```json
{
    "address": "TRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
```

**Response:**
```json
{
    "decimals": 6,
    "balance": "1000000",
    "symbol": "TRX"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/getBalance" \
     -H "Content-Type: application/json" \
     -d '{"address": "TRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"}'
```

### 3. Get Contract (Active Transaction)
**POST** `/getContract`

Retrieves the current active transaction from the payment terminal contract.

**Request Body:**
```json
{
    "contractAddress": "TBg8fwgRfHmSt9dhWjfRpBpfXy89YirPuX"
}
```

**Response:**
```json
{
    "id": 1,
    "amount": "1000000",
    "payer": "TRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "paid": false,
    "timestamp": 1692825600,
    "description": "Payment for service",
    "cancelled": false,
    "merchantName": "Test Merchant",
    "merchantLocation": "Online",
    "itemizedList": "Item 1, Item 2",
    "requestedTokenContract": "TRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/getContract" \
     -H "Content-Type: application/json" \
     -d '{"contractAddress": "TBg8fwgRfHmSt9dhWjfRpBpfXy89YirPuX"}'
```

### 4. Write Contract (Pay Active Transaction)
**POST** `/writeContract`

Pays the currently active transaction using the `payActiveTransaction` function.

**Request Body:**
```json
{
    "privateKey": "your_private_key_hex",
    "amount": 1000000
}
```

**Parameters:**
- `privateKey`: Your private key (required)
- `amount`: Amount in SUN (1 TRX = 1,000,000 SUN). Optional - use for TRX payments, omit for TRC-20 token payments

**Response:**
```json
{
    "txHash": "transaction_hash_here"
}
```

**Example - Pay with TRX:**
```bash
curl -X POST "http://localhost:8000/writeContract" \
     -H "Content-Type: application/json" \
     -d '{
         "privateKey": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
         "amount": 3000000
     }'
```

**Note on Amount**: The amount should be in SUN (the smallest unit of TRX). 
- 1 TRX = 1,000,000 SUN
- So if the contract shows amount: "3000000", that's 3 TRX
- Use the exact amount value from `getContract` response

**Example - Pay with TRC-20 tokens:**
```bash
curl -X POST "http://localhost:8000/writeContract" \
     -H "Content-Type: application/json" \
     -d '{
         "privateKey": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
     }'
```

### 5. Health Check
**GET** `/health`

Simple health check endpoint.

**Response:**
```json
{
    "status": "healthy",
    "network": "NILE"
}
```

## Important Notes

1. **Security Warning**: This API expects private keys to be sent with requests. In production, implement proper authentication and never expose private keys.

2. **NILE Testnet**: This API is configured for the TRON NILE testnet. You can get test TRX from the [TRON faucet](https://nileex.io/join/getJoinPage).

3. **Amount Format**: All amounts are in SUN (the smallest unit of TRX). 1 TRX = 1,000,000 SUN.

4. **Token Payments**: For TRC-20 token payments, you need to approve the contract to spend tokens before calling the payment function.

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
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
