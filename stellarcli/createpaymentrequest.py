#!/usr/bin/env python3
"""
Create Payment Request - Stellar Soroban Contract CLI
Calls set_active_transaction on the payment terminal contract
"""

from stellar_sdk import Keypair, Server, SorobanServer, TransactionBuilder, Network
from stellar_sdk.address import Address
from stellar_sdk import scval
import time

# ============== CONFIGURATION - EDIT THESE VALUES ==============
CONTRACT_ADDRESS = "CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG"
OWNER_SECRET_KEY = "SDGHIAKCD6DYNIJIYR3RBPSDPCSK3X3KNAPTSKUBYL5F2F2CYTNWWONL"  # Replace with your owner secret key
HORIZON_URL = "https://horizon-testnet.stellar.org"
SOROBAN_URL = "https://soroban-testnet.stellar.org"

# Payment Request Details
AMOUNT = 1000000  # Amount in stroops (1 XLM = 10,000,000 stroops)
DESCRIPTION = "Test Payment Request"
MERCHANT_NAME = "Sigma Shop"
MERCHANT_LOCATION = "Sigma City"
ITEMIZED_LIST = '[{"name":"Test Item","quantity":"1","value":"1"}]'
TOKEN_CONTRACT = "CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQAHHYGBY6Q3"  # Native XLM token contract
# ================================================================

def create_payment_request():
    """Create a new active transaction (payment request) on the contract"""
    try:
        print(f"Creating payment request on contract: {CONTRACT_ADDRESS}")
        print(f"Amount: {AMOUNT} stroops")
        print(f"Description: {DESCRIPTION}")
        print(f"Merchant: {MERCHANT_NAME} @ {MERCHANT_LOCATION}")
        
        # Initialize servers
        horizon_server = Server(HORIZON_URL)
        soroban_server = SorobanServer(SOROBAN_URL)
        
        # Load owner keypair
        owner_keypair = Keypair.from_secret(OWNER_SECRET_KEY)
        print(f"Owner address: {owner_keypair.public_key}")
        
        # Load the owner account from the blockchain
        source_account = horizon_server.load_account(owner_keypair.public_key)
        print(f"Account sequence: {source_account.sequence}")
        
        # Build transaction for set_active_transaction contract call
        # Function signature: set_active_transaction(e: Env, caller: Address, amount: i128, description: String, 
        #                                           merchant_name: String, merchant_location: String, 
        #                                           itemized_list: String, requested_token_contract: Address)
        transaction = (
            TransactionBuilder(
                source_account=source_account,
                network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
                base_fee=100000,  # Higher fee for contract calls
            )
            .append_invoke_contract_function_op(
                contract_id=CONTRACT_ADDRESS,
                function_name="set_active_transaction",
                parameters=[
                    scval.to_address(owner_keypair.public_key),  # caller (must be owner)
                    scval.to_int128(AMOUNT),                     # amount
                    scval.to_string(DESCRIPTION),                # description
                    scval.to_string(MERCHANT_NAME),              # merchant_name
                    scval.to_string(MERCHANT_LOCATION),          # merchant_location
                    scval.to_string(ITEMIZED_LIST),              # itemized_list
                    scval.to_address(TOKEN_CONTRACT),            # requested_token_contract
                ],
            )
            .set_timeout(30)
            .build()
        )
        
        print("Built transaction, simulating...")
        
        # Simulate first to get proper auth and fees
        simulate_response = soroban_server.simulate_transaction(transaction)
        print(f"Simulation result: {simulate_response}")
        
        if hasattr(simulate_response, 'error') and simulate_response.error:
            print(f"❌ Simulation failed: {simulate_response.error}")
            return False
        
        # Prepare the transaction with simulation results
        if hasattr(simulate_response, 'results') and simulate_response.results:
            transaction = soroban_server.prepare_transaction(transaction, simulate_response)
            print("Transaction prepared with simulation results")
        
        # Sign the transaction
        transaction.sign(owner_keypair)
        print("Transaction signed")
        
        # Submit to Stellar network
        print("Submitting transaction to network...")
        response = horizon_server.submit_transaction(transaction)
        
        if response.get("successful"):
            print("✅ Payment request created successfully!")
            print(f"   Transaction Hash: {response['hash']}")
            print(f"   Ledger: {response.get('ledger_sequence')}")
            print(f"   Fee Charged: {response.get('fee_charged')} stroops")
            return True
        else:
            print(f"❌ Transaction failed: {response}")
            return False
            
    except Exception as e:
        print(f"❌ Error creating payment request: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=== Stellar Payment Terminal - Create Payment Request ===")
    success = create_payment_request()
    exit(0 if success else 1)
