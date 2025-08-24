from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Any, Dict, List
from tronpy import Tron
from tronpy.keys import PrivateKey
import json
import os

app = FastAPI(title="TRON Payment Terminal API - NILE Testnet", version="1.0.0")

# Contract address on NILE testnet
CONTRACT_ADDRESS = "TBg8fwgRfHmSt9dhWjfRpBpfXy89YirPuX"

# Initialize Tron client for NILE testnet
tron = Tron(network='nile')

# Load ABI if available (optional for basic functionality)
ABI_PATH = "abi.txt"
CONTRACT_ABI = None
if os.path.exists(ABI_PATH):
    try:
        with open(ABI_PATH, "r") as f:
            CONTRACT_ABI = json.load(f)
    except Exception as e:
        print(f"Warning: Could not load ABI file: {e}")

class PrivateKeyRequest(BaseModel):
    privateKey: str

class BalanceRequest(BaseModel):
    address: str

class ContractRequest(BaseModel):
    contractAddress: str

class PayActiveTransactionRequest(BaseModel):
    privateKey: str
    # Removed amount parameter - contract will use the amount from activeTransaction

@app.get("/")
def read_root():
    return {
        "message": "TRON Payment Terminal API - NILE Testnet", 
        "contract_address": CONTRACT_ADDRESS,
        "network": "NILE"
    }


@app.get("/generateKeypair")
def generate_keypair():
    """
    Generate a TRON Keypair
    Output: private key and address
    """
    try:
        private_key = PrivateKey.random()
        address = private_key.public_key.to_base58check_address()
        return { 
            "privateKey": private_key.hex(),
            "address": address
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error generating keypair: {str(e)}")

@app.post("/getAddressFromPrivateKey")
def get_address_from_private_key(request: PrivateKeyRequest):
    """
    Get TRON address from private key
    Input: privateKey (string)
    Output: address (string)
    """
    try:
        # Remove '0x' prefix if present
        private_key_hex = request.privateKey
        if private_key_hex.startswith('0x'):
            private_key_hex = private_key_hex[2:]
            
        private_key = PrivateKey(bytes.fromhex(private_key_hex))
        address = private_key.public_key.to_base58check_address()
        return {"address": address}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid private key: {str(e)}")

@app.post("/getBalance")
def get_balance(request: BalanceRequest):
    """
    Get TRX balance for an address
    Input: address (string)
    Output: decimals (number), balance (bigint), symbol (string)
    """
    try:
        account = tron.get_account(request.address)
        balance = account.get("balance", 0)
        
        return {
            "decimals": 6,  # TRX has 6 decimals
            "balance": str(balance),  # Balance in SUN (smallest unit)
            "symbol": "TRX"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error getting balance: {str(e)}")

@app.post("/getContract")
def get_contract(request: ContractRequest):
    """
    Get active transaction from the payment terminal contract
    Input: contractAddress (string)
    Output: activeTransaction (complete transaction object)
    """
    try:
        contract = tron.get_contract(request.contractAddress)
        
        # Call the getActiveTransactionFields function
        result = contract.functions.getActiveTransactionFields()
        
        # Parse the result according to the contract structure
        active_transaction = {
            "id": result[0],
            "amount": str(result[1]),
            "payer": result[2],
            "paid": result[3],
            "timestamp": result[4],
            "description": result[5],
            "cancelled": result[6],
            "merchantName": result[7],
            "merchantLocation": result[8],
            "itemizedList": result[9],
            "requestedTokenContract": result[10]
        }
        
        return active_transaction
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading contract: {str(e)}")

@app.post("/writeContract")
def write_contract(request: PayActiveTransactionRequest):
    """
    Pay the active transaction
    Input: privateKey (amount comes from activeTransaction in contract)
    Output: txHash
    """
    try:
        # Remove '0x' prefix if present
        private_key_hex = request.privateKey
        if private_key_hex.startswith('0x'):
            private_key_hex = private_key_hex[2:]
            
        private_key = PrivateKey(bytes.fromhex(private_key_hex))
        address = private_key.public_key.to_base58check_address()
        
        # Get contract instance
        contract = tron.get_contract(CONTRACT_ADDRESS)
        
        # First, get the active transaction to find the required amount and token type
        try:
            print(f"DEBUG: Getting active transaction to determine payment amount")
            # Use the same pattern as getContract endpoint
            active_tx = contract.functions.getActiveTransactionFields()
            required_amount = active_tx[1]  # amount is the second field
            requested_token_contract = active_tx[10]  # requestedTokenContract is the 11th field (index 10)
            print(f"DEBUG: Active transaction requires {required_amount} SUN")
            print(f"DEBUG: Requested token contract: {requested_token_contract}")
            
            if required_amount <= 0:
                raise HTTPException(status_code=400, detail="No active transaction or invalid amount")
            
            # Check if it's native TRX (address(0)) or ERC20 token
            # In TRON, address(0) is represented as T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb
            is_native_trx = requested_token_contract == "T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb"
            print(f"DEBUG: Is native TRX payment: {is_native_trx}")
            print(f"DEBUG: Token contract: {requested_token_contract}")
                
        except Exception as e:
            print(f"DEBUG: Failed to get active transaction: {e}")
            raise HTTPException(status_code=400, detail=f"Could not get active transaction: {str(e)}")
        
        # Build transaction for payActiveTransaction with the correct parameters
        if is_native_trx:
            print(f"DEBUG: Paying active transaction with {required_amount} SUN (native TRX)")
            call_value = required_amount
        else:
            print(f"DEBUG: Paying active transaction with 0 SUN (ERC20 token payment)")
            call_value = 0
        
        try:
            # Use the tron.trx.trigger_smart_contract method directly
            result = tron.trx.trigger_smart_contract(
                owner_address=address,
                contract_address=CONTRACT_ADDRESS,
                function_selector="payActiveTransaction()",
                parameter="",  # No parameters for this function
                call_value=call_value,  # Use correct amount based on token type
                fee_limit=10_000_000
            )
            
            # Sign the transaction
            signed_result = result.sign(private_key)
            
            # Broadcast the transaction
            broadcast_result = signed_result.broadcast()
            
            if hasattr(broadcast_result, 'txid'):
                txid = broadcast_result.txid
            elif hasattr(broadcast_result, 'transaction'):
                txid = broadcast_result.transaction.txID
            else:
                txid = str(broadcast_result)
            
            payment_type = "native TRX" if is_native_trx else "ERC20 token"
            return {"txHash": txid, "result": {"success": True, "amount_paid": required_amount, "payment_type": payment_type, "note": f"Paid active transaction ({payment_type})"}}
            
        except Exception as e:
            print(f"DEBUG: trigger_smart_contract failed: {e}")
            
            # Fallback: Try using contract functions with manual value setting
            txn = contract.functions.payActiveTransaction()
            txn = txn.with_owner(address).fee_limit(10_000_000)
            built_txn = txn.build()
            
            # Try to set call value if possible
            try:
                if hasattr(built_txn.raw_data.contract[0].parameter, 'value'):
                    built_txn.raw_data.contract[0].parameter.value.call_value = call_value
            except Exception as value_error:
                print(f"DEBUG: Could not set call_value: {value_error}")
            
            signed_txn = built_txn.sign(private_key)
            result = signed_txn.broadcast()
            
            payment_type = "native TRX" if is_native_trx else "ERC20 token"
            return {"txHash": result.get("txid", result), "result": {"success": True, "amount_paid": required_amount, "payment_type": payment_type, "note": f"Paid active transaction ({payment_type}, fallback method)"}}
        
    except ValueError as e:
        # Handle tronpy specific errors
        print(f"DEBUG: ValueError in writeContract: {e}")
        raise HTTPException(status_code=400, detail=f"TRON error: {str(e)}")
    except Exception as e:
        print(f"DEBUG: Exception in writeContract: {e}")
        raise HTTPException(status_code=500, detail=f"Error writing to contract: {str(e) if str(e) else 'Unknown error occurred'}")

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "network": "NILE"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
