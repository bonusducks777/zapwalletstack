#!/usr/bin/env python3
"""
Cancel Active Transaction - Stellar Soroban Contract CLI
Calls cancel_active_transaction on the payment terminal contract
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
# ================================================================

def cancel_active_transaction():
    """Cancel the current active transaction on the contract"""
    try:
        print(f"Cancelling active transaction on contract: {CONTRACT_ADDRESS}")
        
        # Initialize servers
        horizon_server = Server(HORIZON_URL)
        soroban_server = SorobanServer(SOROBAN_URL)
        
        # Load owner keypair
        owner_keypair = Keypair.from_secret(OWNER_SECRET_KEY)
        print(f"Owner address: {owner_keypair.public_key}")
        
        # Load the owner account from the blockchain
        source_account = horizon_server.load_account(owner_keypair.public_key)
        print(f"Account sequence: {source_account.sequence}")
        
        # Build transaction for cancel_active_transaction contract call
        # Function signature: cancel_active_transaction(e: Env, caller: Address) -> Result<(), Err>
        transaction = (
            TransactionBuilder(
                source_account=source_account,
                network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
                base_fee=100000,  # Higher fee for contract calls
            )
            .append_invoke_contract_function_op(
                contract_id=CONTRACT_ADDRESS,
                function_name="cancel_active_transaction",
                parameters=[
                    scval.to_address(owner_keypair.public_key),  # caller (must be owner)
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
            print("✅ Active transaction cancelled successfully!")
            print(f"   Transaction Hash: {response['hash']}")
            print(f"   Ledger: {response.get('ledger_sequence')}")
            print(f"   Fee Charged: {response.get('fee_charged')} stroops")
            return True
        else:
            print(f"❌ Transaction failed: {response}")
            return False
            
    except Exception as e:
        print(f"❌ Error cancelling active transaction: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=== Stellar Payment Terminal - Cancel Active Transaction ===")
    success = cancel_active_transaction()
    exit(0 if success else 1)
