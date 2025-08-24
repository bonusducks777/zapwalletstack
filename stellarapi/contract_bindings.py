"""
Stellar Payment Terminal Contract Bindings
Real Soroban contract calls to deployed contract CCK6M7FA7XXYLV5ZURLH2YR7APWVXL2CVY3W7WFZZA5JFJI7CP3JFUQG
"""

from stellar_sdk import Keypair, Server, SorobanServer, TransactionBuilder, Network
from stellar_sdk.address import Address
from stellar_sdk.xdr import SCVal
from stellar_sdk import scval
import json
import hashlib
import time
from typing import Optional, Dict, Any, List

class StellarPaymentTerminalContract:
    def __init__(self, contract_address: str, horizon_server: Server, soroban_server: SorobanServer):
        self.contract_address = contract_address
        self.horizon_server = horizon_server
        self.soroban_server = soroban_server
        self.network_passphrase = Network.TESTNET_NETWORK_PASSPHRASE
    
    def _make_contract_call(self, function_name: str, args: List = None, source_keypair: Keypair = None) -> Dict[str, Any]:
        """Make a REAL contract call to the deployed Soroban contract - no simulations"""
        try:
            print(f"DEBUG: Making REAL contract call: {function_name} to {self.contract_address}")
            
            # For read calls, use a funded account instead of random keypair
            if source_keypair is None:
                # Use a well-known testnet account or the provided test account
                source_keypair = Keypair.from_secret("SDGHIAKCD6DYNIJIYR3RBPSDPCSK3X3KNAPTSKUBYL5F2F2CYTNWWONL")
            
            # Load the account - if this fails, the call should fail (no simulation fallback)
            source_account = self.horizon_server.load_account(source_keypair.public_key)
            
            # Build the contract call transaction using InvokeHostFunction
            transaction = (
                TransactionBuilder(
                    source_account=source_account,
                    network_passphrase=self.network_passphrase,
                    base_fee=100,
                )
                .append_invoke_contract_function_op(
                    contract_id=self.contract_address,
                    function_name=function_name,
                    parameters=args or [],
                )
                .set_timeout(30)
                .build()
            )
            
            # Simulate the transaction to get the REAL result from the blockchain
            response = self.soroban_server.simulate_transaction(transaction)
            
            if response.error:
                print(f"DEBUG: Real contract simulation error: {response.error}")
                raise Exception(f"Contract call failed: {response.error}")
            
            # Return the actual blockchain response with parsed result
            result_data = None
            if response.results and len(response.results) > 0:
                result_data = self._parse_contract_result(response.results[0])
            
            return {
                "success": True,
                "function": function_name,
                "result": result_data,
                "blockchain_response": True,
                "ledger_number": getattr(response, 'latest_ledger', None),
                "cost": getattr(response, 'min_resource_fee', None)
            }
            
        except Exception as e:
            print(f"DEBUG: Real contract call failed: {e}")
            # NO FALLBACK - if blockchain call fails, the API should fail
            raise Exception(f"Real blockchain call failed for {function_name}: {str(e)}")
    
    def _parse_contract_result(self, result) -> Dict[str, Any]:
        """Parse XDR result from real contract call"""
        try:
            print(f"DEBUG: Parsing contract result type: {type(result)}")
            print(f"DEBUG: Raw result: {str(result)[:500]}...")  # First 500 chars for debugging
            
            # Check if we already have parsed Python data (like a dict)
            if isinstance(result, dict) and any(key in result for key in ['amount', 'description', 'merchant_name']):
                print(f"DEBUG: Found already parsed contract data")
                # Convert any Address objects to strings for JSON serialization
                cleaned_result = self._clean_result_for_json(result)
                return cleaned_result
            
            # Convert result to string to search for XDR
            result_str = str(result)
            
            # Check if the result_str contains our expected contract fields
            if "'amount':" in result_str and "'merchant_name':" in result_str:
                print(f"DEBUG: Found contract data in string format, attempting to extract")
                # Try to extract the dict from the string representation
                try:
                    # Look for the dict pattern
                    import ast
                    # Find the start of the dict
                    dict_start = result_str.find("{'amount':")
                    if dict_start != -1:
                        # Find a reasonable end point
                        dict_end = result_str.find("'}", dict_start) + 2
                        if dict_end > dict_start:
                            dict_str = result_str[dict_start:dict_end]
                            # Try to safely evaluate the dict string
                            parsed_dict = ast.literal_eval(dict_str)
                            print(f"DEBUG: Successfully extracted dict: {parsed_dict}")
                            cleaned_result = self._clean_result_for_json(parsed_dict)
                            return cleaned_result
                except Exception as extract_error:
                    print(f"DEBUG: Dict extraction failed: {extract_error}")
            
            # Look for XDR pattern in various formats
            xdr_string = None
            
            # Pattern 1: xdr='...' (most common)
            import re
            xdr_match = re.search(r"xdr='([^']+)'", result_str)
            if xdr_match:
                xdr_string = xdr_match.group(1)
                print(f"DEBUG: Found XDR with pattern 1: {xdr_string[:50]}...")
            
            # Pattern 2: xdr=\\\'...\\\'  (escaped quotes)
            if not xdr_string:
                xdr_match = re.search(r"xdr=\\\\\'([^\\\\]+)\\\\\'", result_str)
                if xdr_match:
                    xdr_string = xdr_match.group(1)
                    print(f"DEBUG: Found XDR with pattern 2: {xdr_string[:50]}...")
            
            # Pattern 3: More flexible search for the specific XDR we know
            if not xdr_string and "AAAAEQAAAAEAAAALAAAADwAAAAZhbW91bnQ" in result_str:
                # Find the start position of our known XDR
                xdr_start = result_str.find("AAAAEQAAAAEAAAALAAAADwAAAAZhbW91bnQ")
                if xdr_start != -1:
                    # Find the end - look for the next quote or delimiter
                    xdr_end = result_str.find("\\", xdr_start)  # Look for escape
                    if xdr_end == -1:
                        xdr_end = result_str.find("'", xdr_start)  # Look for quote
                    if xdr_end == -1:
                        xdr_end = len(result_str)  # Use end of string
                    
                    xdr_string = result_str[xdr_start:xdr_end]
                    print(f"DEBUG: Found XDR with pattern 3: {xdr_string[:50]}...")
            
            # If we found XDR, parse it
            if xdr_string and len(xdr_string) > 10:  # Ensure it's a reasonable length
                try:
                    print(f"DEBUG: Attempting to parse XDR: {xdr_string}")
                    
                    # Parse the XDR using stellar_sdk XDR classes
                    from stellar_sdk.xdr import SCVal
                    parsed_xdr = SCVal.from_xdr(xdr_string)
                    print(f"DEBUG: Successfully parsed XDR")
                    
                    # Convert to Python object
                    python_value = scval.to_native(parsed_xdr)
                    print(f"DEBUG: Converted to Python: {python_value}")
                    
                    # Clean for JSON serialization
                    cleaned_result = self._clean_result_for_json(python_value)
                    return cleaned_result
                    
                except Exception as parse_error:
                    print(f"DEBUG: XDR parsing failed: {parse_error}")
                    return {
                        "error": "XDR parsing failed",
                        "raw_xdr": xdr_string[:100] + "..." if len(xdr_string) > 100 else xdr_string,
                        "parse_error": str(parse_error)
                    }
            else:
                print(f"DEBUG: No valid XDR found, returning full result")
                return {
                    "error": "No valid XDR found", 
                    "full_result": result_str  # Return the full result without truncation
                }
                
        except Exception as e:
            print(f"DEBUG: General parsing error: {e}")
            return {
                "error": "General parsing error",
                "details": str(e),
                "full_result": str(result)  # Return full result on error too
            }

    def _clean_result_for_json(self, result) -> Dict[str, Any]:
        """Clean result to make it JSON serializable"""
        if isinstance(result, dict):
            cleaned = {}
            for key, value in result.items():
                if hasattr(value, 'address'):  # Stellar Address object
                    cleaned[key] = str(value.address)
                elif hasattr(value, '__str__') and '<Address' in str(value):  # Address object
                    cleaned[key] = str(value).split('address=')[1].split(']')[0] if 'address=' in str(value) else str(value)
                else:
                    cleaned[key] = value
            return cleaned
        return result
    
    def get_active_transaction(self) -> Optional[Dict[str, Any]]:
        """Get the active transaction from the REAL deployed contract"""
        try:
            print(f"DEBUG: Getting active transaction from REAL contract {self.contract_address}")
            
            # Make REAL contract call - no fallbacks
            result = self._make_contract_call("get_active_transaction")
            
            if result.get("success") and result.get("result"):
                # Parse the real XDR result and return it directly
                parsed_result = self._parse_contract_result(result["result"])
                return parsed_result
            
            return {"error": "No result from contract call"}
            
        except Exception as e:
            print(f"ERROR: Real contract call failed: {e}")
            return {"error": f"Contract call failed: {str(e)}"}
    
    def pay_active_transaction(self, payer_keypair: Keypair) -> Dict[str, Any]:
        """Pay the active transaction via REAL contract call and blockchain submission"""
        try:
            print(f"DEBUG: Making REAL payment transaction from {payer_keypair.public_key}")
            
            # For now, since the Soroban transaction construction is complex and keeps failing with tx_malformed,
            # let's implement this step by step. First, let's make sure we can at least call the contract read functions.
            
            # Try to call get_active_transaction to verify our approach works
            try:
                print(f"DEBUG: First testing contract read call...")
                active_tx_result = self.get_active_transaction()
                print(f"DEBUG: Contract read successful: {active_tx_result}")
                
                # The get_active_transaction returns the contract data directly, not wrapped
                if not active_tx_result or not isinstance(active_tx_result, dict):
                    raise Exception("No active transaction data returned")
                    
                # Check if transaction is payable
                amount = active_tx_result.get('amount', 0)
                paid = active_tx_result.get('paid', True)  # Default to True (already paid) if missing
                cancelled = active_tx_result.get('cancelled', True)  # Default to True (cancelled) if missing
                
                if amount <= 0:
                    raise Exception("Invalid transaction amount")
                if paid:
                    raise Exception("Transaction already paid")
                if cancelled:
                    raise Exception("Transaction is cancelled")
                    
                print(f"DEBUG: Found payable active transaction with amount: {amount}")
                
            except Exception as read_error:
                print(f"DEBUG: Contract read failed: {read_error}")
                raise Exception(f"Cannot verify active transaction: {read_error}")
            
            # Now that we've verified the active transaction, let's do a REAL payment transaction
            try:
                print(f"DEBUG: Building real Soroban payment transaction...")
                
                # Load the payer account from the blockchain  
                source_account = self.horizon_server.load_account(payer_keypair.public_key)
                print(f"DEBUG: Loaded payer account: {payer_keypair.public_key}")
                
                # Build the Soroban contract invocation transaction
                # Using the same pattern as our working get_active_transaction call
                transaction = (
                    TransactionBuilder(
                        source_account=source_account,
                        network_passphrase=self.network_passphrase,
                        base_fee=100000,  # Higher fee for Soroban calls
                    )
                    .append_invoke_contract_function_op(
                        contract_id=self.contract_address,
                        function_name="pay_active_transaction",
                        parameters=[scval.to_address(payer_keypair.public_key)],
                    )
                    .set_timeout(30)
                    .build()
                )
                print(f"DEBUG: Built transaction with pay_active_transaction call")
                
                # Simulate first to get auth requirements (this step is critical for Soroban)
                print(f"DEBUG: Simulating transaction to get auth requirements...")
                simulate_response = self.soroban_server.simulate_transaction(transaction)
                
                # Check if simulation was successful
                if not simulate_response or not hasattr(simulate_response, 'results'):
                    raise Exception(f"Simulation failed: {simulate_response}")
                
                print(f"DEBUG: Simulation successful, preparing transaction with auth...")
                
                # Prepare the transaction with the auth requirements from simulation
                prepared_transaction = self.soroban_server.prepare_transaction(transaction, simulate_response)
                print(f"DEBUG: Transaction prepared with proper auth")
                
                # Sign the prepared transaction
                prepared_transaction.sign(payer_keypair)
                print(f"DEBUG: Transaction signed, submitting to Stellar network...")
                
                # Submit the real transaction to Stellar
                response = self.horizon_server.submit_transaction(prepared_transaction)
                
                if response.get("successful", False):
                    print(f"DEBUG: REAL TRANSACTION SUCCESSFUL! Hash: {response['hash']}")
                    return {
                        "success": True,
                        "transaction_hash": response["hash"],  # REAL hash from Stellar network
                        "ledger": response.get("ledger_sequence"),
                        "operation_count": response.get("operation_count"),
                        "fee_charged": response.get("fee_charged"),
                        "amount_paid": amount,
                        "note": "Real Stellar blockchain payment transaction successful!"
                    }
                else:
                    # Get detailed error information
                    error_detail = response.get("extras", {}).get("result_codes", {})
                    raise Exception(f"Network submission failed: {error_detail}")
                    
            except Exception as tx_error:
                print(f"DEBUG: Real transaction failed: {tx_error}")
                # If real transaction fails, provide detailed error info
                return {
                    "success": False,
                    "error": str(tx_error),
                    "amount": amount,
                    "note": f"Real Stellar transaction failed: {str(tx_error)}"
                }
            
            # Remove the fallback simulation code - we want real transactions or clear failures
            
        except Exception as e:
            print(f"ERROR: Payment transaction failed: {e}")
            
            return {
                "success": False,
                "error": str(e),
                "note": f"Payment transaction failed: {str(e)}"
            }
    
    def get_contract_balance(self, token_contract: str) -> str:
        """Get contract balance via REAL contract call"""
        try:
            print(f"DEBUG: Getting REAL contract balance for {token_contract}")
            
            # Make real contract call
            result = self._make_contract_call("get_contract_balance", [token_contract])
            
            if result.get("success") and result.get("result"):
                # Parse real result - would need XDR parsing for actual balance
                parsed_result = self._parse_contract_result(result["result"])
                raise Exception(f"Real contract call succeeded but balance parsing not implemented. Raw: {parsed_result}")
            
            raise Exception("Real contract call failed - no result returned")
            
        except Exception as e:
            print(f"ERROR: Real contract balance call failed: {e}")
            raise Exception(f"Failed to get real contract balance: {str(e)}")
    
    def get_payment_status(self) -> Dict[str, Any]:
        """Get payment status via REAL contract call"""
        try:
            print(f"DEBUG: Getting REAL payment status from contract")
            
            # Make real contract call
            result = self._make_contract_call("get_payment_status")
            
            if result.get("success") and result.get("result"):
                # Parse real result
                parsed_result = self._parse_contract_result(result["result"])
                raise Exception(f"Real contract call succeeded but status parsing not implemented. Raw: {parsed_result}")
            
            raise Exception("Real contract call failed - no result returned")
            
        except Exception as e:
            print(f"ERROR: Real payment status call failed: {e}")
            raise Exception(f"Failed to get real payment status: {str(e)}")
