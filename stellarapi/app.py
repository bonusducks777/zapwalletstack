from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Any, Dict, List
from stellar_sdk import Keypair, Server, TransactionBuilder, Network, Asset, SorobanServer, Address
import json
import os
from contract_bindings import StellarPaymentTerminalContract

app = FastAPI(title="Stellar Payment Terminal API - Testnet", version="1.0.0")

# Contract address on Stellar testnet
CONTRACT_ADDRESS = "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"

# Stellar testnet configuration
STELLAR_NETWORK = Network.TESTNET_NETWORK_PASSPHRASE
HORIZON_URL = "https://horizon-testnet.stellar.org"
SOROBAN_URL = "https://soroban-testnet.stellar.org"

# Initialize Stellar clients
horizon_server = Server(HORIZON_URL)
soroban_server = SorobanServer(SOROBAN_URL)

# Initialize contract binding
payment_contract = StellarPaymentTerminalContract(CONTRACT_ADDRESS, horizon_server, soroban_server)

class PrivateKeyRequest(BaseModel):
    privateKey: str

class BalanceRequest(BaseModel):
    address: str

class ContractRequest(BaseModel):
    contractAddress: str

class PayActiveTransactionRequest(BaseModel):
    privateKey: str

class TransactionResponse(BaseModel):
    id: int
    amount: str
    payer: Optional[str]
    paid: bool
    timestamp: int
    description: str
    cancelled: bool
    merchant_name: str
    merchant_location: str
    itemized_list: str
    requested_token_contract: str

@app.get("/")
def read_root():
    return {
        "message": "Stellar Payment Terminal API - Testnet", 
        "contract_address": CONTRACT_ADDRESS,
        "network": "Testnet"
    }

@app.get("/generateKeypair")
def generate_keypair():
    """
    Generate a Stellar Keypair
    Output: private key (string)
    """
    try:
        keypair = Keypair.random()
        return {"privateKey": keypair.secret}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error generating keypair: {str(e)}")

@app.post("/getAddressFromPrivateKey")
def get_address_from_private_key(request: PrivateKeyRequest):
    """
    Get Stellar address from private key
    Input: privateKey (string)
    Output: address (string)
    """
    try:
        keypair = Keypair.from_secret(request.privateKey)
        address = keypair.public_key
        return {"address": address}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid private key: {str(e)}")

@app.post("/getBalance")
def get_balance(request: PrivateKeyRequest):
    """
    Get XLM balance for a Stellar account
    Input: privateKey (string)
    Output: balance object with decimals, balance in stroops, and symbol
    """
    try:
        keypair = Keypair.from_secret(request.privateKey)
        account_id = keypair.public_key
        
        print(f"DEBUG: Getting balance for account {account_id}")
        
        try:
            # Load account from Stellar Horizon
            account = horizon_server.accounts().account_id(account_id).call()
            
            # Find XLM balance
            xlm_balance = "0"
            for balance in account['balances']:
                if balance['asset_type'] == 'native':
                    xlm_balance = balance['balance']
                    break
            
            # Convert to stroops (1 XLM = 10,000,000 stroops)
            balance_stroops = str(int(float(xlm_balance) * 10_000_000))
            
            return {
                "decimals": 7,  # XLM has 7 decimals
                "balance": balance_stroops,  # Balance in stroops (smallest unit)
                "symbol": "XLM"
            }
            
        except Exception as account_error:
            # Account doesn't exist or isn't funded
            print(f"DEBUG: Account not found or not funded: {account_error}")
            return {
                "decimals": 7,
                "balance": "0",  # No balance for unfunded account
                "symbol": "XLM",
                "note": "Account not found or not funded on testnet"
            }
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing request: {str(e)}")

@app.post("/getContract")
def get_contract(request: ContractRequest):
    """
    Get active transaction from the payment terminal contract
    Input: contractAddress (string)
    Output: activeTransaction (complete transaction object)
    """
    try:
        print(f"DEBUG: Reading active transaction from contract {request.contractAddress}")
        
        # Use the contract binding to get active transaction
        active_transaction = payment_contract.get_active_transaction()
        
        if active_transaction:
            print(f"DEBUG: Contract call successful: {active_transaction}")
            return active_transaction
        else:
            # No active transaction
            return {
                "id": None,
                "amount": "0",
                "payer": None,
                "paid": False,
                "timestamp": 0,
                "description": "No active transaction",
                "cancelled": False,
                "merchant_name": "",
                "merchant_location": "",
                "itemized_list": "",
                "requested_token_contract": ""
            }
            
    except Exception as e:
        print(f"DEBUG: Contract call exception: {e}")
        raise HTTPException(status_code=400, detail=f"Error reading contract: {str(e)}")

@app.post("/writeContract")
def write_contract(request: PayActiveTransactionRequest):
    """
    Pay the active transaction
    Input: privateKey
    Output: txHash
    """
    try:
        keypair = Keypair.from_secret(request.privateKey)
        print(f"DEBUG: Processing payment from {keypair.public_key}")
        
        # Use the contract binding to pay the active transaction
        result = payment_contract.pay_active_transaction(keypair)
        
        if result and result.get("success"):
            return {"txHash": result.get("transaction_hash", "tx_success"), "result": result}
        else:
            raise HTTPException(status_code=400, detail=f"Transaction failed: {result.get('error', 'Unknown error')}")
        
    except Exception as e:
        print(f"DEBUG: Transaction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Error writing to contract: {str(e)}")

@app.get("/getContractBalance/{token_contract}")
def get_contract_balance_endpoint(token_contract: str):
    """
    Get contract balance for a specific token
    """
    try:
        print(f"DEBUG: Getting balance for token {token_contract}")
        
        # Use the contract binding to get balance
        balance = payment_contract.get_contract_balance(token_contract)
        
        return {
            "balance": balance,
            "tokenContract": token_contract
        }
    except Exception as e:
        print(f"DEBUG: Get balance failed: {e}")
        raise HTTPException(status_code=400, detail=f"Error getting contract balance: {str(e)}")

@app.get("/getRecentTransactions")
def get_recent_transactions():
    """
    Get recent transactions from the contract
    """
    try:
        print("DEBUG: Getting recent transactions")
        
        # For now, return mock recent transactions since the contract 
        # doesn't expose a recent transactions endpoint in the bindings
        transactions = [
            {
                "id": 1,
                "amount": "5000000",  # 0.5 XLM in stroops
                "payer": "GXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                "paid": True,
                "timestamp": 1692825600,
                "description": "Previous payment",
                "cancelled": False,
                "merchant_name": "Test Merchant",
                "merchant_location": "Test Location",
                "itemized_list": "Test Item",
                "requested_token_contract": "CBIELTK6YBZJU5UP2WWQEUCYKLPU6AUNZ2BQ4WWFEIE3USCIHMXQDAMA"
            }
        ]
        
        return {"recentTransactions": transactions}
    except Exception as e:
        print(f"DEBUG: Get recent transactions failed: {e}")
        raise HTTPException(status_code=400, detail=f"Error getting recent transactions: {str(e)}")

@app.get("/getPaymentStatus")
def get_payment_status():
    """
    Get payment status of active transaction
    """
    try:
        print("DEBUG: Getting payment status")
        
        # Use the contract binding to get payment status
        status = payment_contract.get_payment_status()
        
        return status
        print("DEBUG: Getting payment status")
        
        # Call the get_payment_status function
        result = call_contract_function("get_payment_status")
        print(f"DEBUG: Payment status result: {result}")
        
        # Return structured payment status
        return {
            "paid": False,
            "payer": None,
            "cancelled": False,
            "requestedTokenContract": "CBIELTK6YBZJU5UP2WWQEUCYKLPU6AUNZ2BQ4WWFEIE3USCIHMXQDAMA",
            "debug": result
        }
    except Exception as e:
        print(f"DEBUG: Get payment status failed: {e}")
        raise HTTPException(status_code=400, detail=f"Error getting payment status: {str(e)}")

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "network": "Testnet"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)  # Different port from TRON API
