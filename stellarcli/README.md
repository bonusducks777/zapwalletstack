# Stellar Payment Terminal CLI Scripts

Three Python CLI scripts for interacting with the Stellar Soroban payment terminal contract.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Edit the configuration variables at the top of each script:
   - `CONTRACT_ADDRESS`: The deployed contract address
   - `OWNER_SECRET_KEY`: Your Stellar secret key (must be contract owner)
   - `HORIZON_URL` / `SOROBAN_URL`: Stellar network URLs

## Scripts

### 1. Create Payment Request (`createpaymentrequest.py`)

Creates a new active transaction (payment request) on the contract.

**Edit these variables:**
- `AMOUNT`: Payment amount in stroops (1 XLM = 10,000,000 stroops)
- `DESCRIPTION`: Payment description
- `MERCHANT_NAME`: Your merchant/shop name
- `MERCHANT_LOCATION`: Your location
- `ITEMIZED_LIST`: JSON string of items (optional)
- `TOKEN_CONTRACT`: Token contract address (use XLM native token or custom)

**Usage:**
```bash
python createpaymentrequest.py
```

### 2. Clear Active Transaction (`clearactivetransaction.py`)

Clears/removes the current active transaction from the contract.

**Usage:**
```bash
python clearactivetransaction.py
```

### 3. Cancel Active Transaction (`cancelactivetransaction.py`) 

Cancels the current active transaction (marks it as cancelled).

**Usage:**
```bash
python cancelactivetransaction.py
```

## Configuration

All scripts use the same configuration section at the top:

```python
# ============== CONFIGURATION - EDIT THESE VALUES ==============
CONTRACT_ADDRESS = "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"
OWNER_SECRET_KEY = "SDGHIAKCD6DYNIJIYR3RBPSDPCSK3X3KNAPTSKUBYL5F2F2CYTNWWONL"
HORIZON_URL = "https://horizon-testnet.stellar.org"
SOROBAN_URL = "https://soroban-testnet.stellar.org"
# ================================================================
```

## Notes

- Scripts are designed for Stellar Testnet by default
- All operations require the caller to be the contract owner
- Scripts will show transaction hashes and fees upon success
- Error handling includes full stack traces for debugging

## Contract Functions

The scripts call these Soroban contract functions:

1. `set_active_transaction(caller, amount, description, merchant_name, merchant_location, itemized_list, token_contract)`
2. `clear_active_transaction(caller)` 
3. `cancel_active_transaction(caller)`

Refer to `/stellar/payment_terminal_soroban/src/lib.rs` for the full contract source code.
