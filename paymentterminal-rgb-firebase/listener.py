# listener.py
"""
Listens for transaction state changes on the PaymentTerminal contract and updates Firebase Realtime Database.

Requires:
- web3 (pip install web3)
- firebase-admin (pip install firebase-admin)
- serviceAccountKey.json (Firebase service account credentials)

Edit the CONFIG section below for your contract and Firebase details.
"""
import time
from web3 import Web3
import firebase_admin
from firebase_admin import credentials, db

# --- CONFIG ---
RPC_URL = 'https://spicy-rpc.chiliz.com'  # Your chain RPC
CONTRACT_ADDRESS = '0x2e0f3F84CA4Da3F006C326beeb62194C1F7965A2'  # Your contract
#the abi is old but doesnt affect use
ABI = [
	{
		"inputs": [],
		"name": "cancelActiveTransaction",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "clearActiveTransaction",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "address",
				"name": "_owner",
				"type": "address"
			}
		],
		"stateMutability": "nonpayable",
		"type": "constructor"
	},
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "address",
				"name": "to",
				"type": "address"
			},
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			}
		],
		"name": "FundsWithdrawn",
		"type": "event"
	},
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"indexed": False,
				"internalType": "string",
				"name": "description",
				"type": "string"
			}
		],
		"name": "NewActiveTransaction",
		"type": "event"
	},
	{
		"inputs": [],
		"name": "payActiveTransaction",
		"outputs": [],
		"stateMutability": "payable",
		"type": "function"
	},
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"indexed": False,
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			}
		],
		"name": "PaymentReceived",
		"type": "event"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "description",
				"type": "string"
			}
		],
		"name": "setActiveTransaction",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			}
		],
		"name": "TransactionCancelled",
		"type": "event"
	},
	{
		"stateMutability": "payable",
		"type": "fallback"
	},
	{
		"inputs": [
			{
				"internalType": "address payable",
				"name": "to",
				"type": "address"
			}
		],
		"name": "withdraw",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"stateMutability": "payable",
		"type": "receive"
	},
	{
		"inputs": [],
		"name": "activeTransaction",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "paid",
				"type": "bool"
			},
			{
				"internalType": "uint256",
				"name": "timestamp",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "description",
				"type": "string"
			},
			{
				"internalType": "bool",
				"name": "cancelled",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "getActiveTransactionFields",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "paid",
				"type": "bool"
			},
			{
				"internalType": "uint256",
				"name": "timestamp",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "description",
				"type": "string"
			},
			{
				"internalType": "bool",
				"name": "cancelled",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "getAllRecentTransactions",
		"outputs": [
			{
				"internalType": "uint256[]",
				"name": "ids",
				"type": "uint256[]"
			},
			{
				"internalType": "uint256[]",
				"name": "amounts",
				"type": "uint256[]"
			},
			{
				"internalType": "address[]",
				"name": "payers",
				"type": "address[]"
			},
			{
				"internalType": "bool[]",
				"name": "paids",
				"type": "bool[]"
			},
			{
				"internalType": "uint256[]",
				"name": "timestamps",
				"type": "uint256[]"
			},
			{
				"internalType": "string[]",
				"name": "descriptions",
				"type": "string[]"
			},
			{
				"internalType": "bool[]",
				"name": "cancelleds",
				"type": "bool[]"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "getContractBalance",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "getPaymentStatus",
		"outputs": [
			{
				"internalType": "bool",
				"name": "paid",
				"type": "bool"
			},
			{
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "cancelled",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "index",
				"type": "uint256"
			}
		],
		"name": "getRecentTransactionFields",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "paid",
				"type": "bool"
			},
			{
				"internalType": "uint256",
				"name": "timestamp",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "description",
				"type": "string"
			},
			{
				"internalType": "bool",
				"name": "cancelled",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "getRecentTransactionsCount",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "MAX_RECENT_TX",
		"outputs": [
			{
				"internalType": "uint8",
				"name": "",
				"type": "uint8"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "owner",
		"outputs": [
			{
				"internalType": "address",
				"name": "",
				"type": "address"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"name": "recentTransactions",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"internalType": "uint256",
				"name": "amount",
				"type": "uint256"
			},
			{
				"internalType": "address",
				"name": "payer",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "paid",
				"type": "bool"
			},
			{
				"internalType": "uint256",
				"name": "timestamp",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "description",
				"type": "string"
			},
			{
				"internalType": "bool",
				"name": "cancelled",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "txCounter",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"stateMutability": "view",
		"type": "function"
	}
]
FIREBASE_DB_URL = 'https://terminal-api-3504c-default-rtdb.europe-west1.firebasedatabase.app'  # Your Firebase DB URL
FIREBASE_CRED_PATH = 'serviceAccountKey.json'
FIREBASE_LED_PATH = '/ledState'  # Path in DB to write LED state
POLL_INTERVAL = 3  # seconds

# --- INIT WEB3 ---
w3 = Web3(Web3.HTTPProvider(RPC_URL))
contract = w3.eth.contract(address=Web3.to_checksum_address(CONTRACT_ADDRESS), abi=ABI)

# --- INIT FIREBASE ---
cred = credentials.Certificate(FIREBASE_CRED_PATH)
firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_DB_URL})
led_ref = db.reference(FIREBASE_LED_PATH)


# --- STATE TRACKING ---
last_status = None

# --- UI STATE LOGIC ---
# States: IDLE, READY, PAID, CANCELLED, ERROR
# You can expand this logic as needed for your demo

def get_ui_state():
	try:
		paid, payer, cancelled = contract.functions.getPaymentStatus().call()
		# Example logic:
		if cancelled:
			return 'CANCELLED'
		if paid:
			return 'PAID'
		# If a transaction is active but not paid/cancelled, treat as READY
		active = contract.functions.getActiveTransactionFields().call()
		if active and active[0] > 0 and active[1] > 0:
			return 'READY'
		# If no active transaction, treat as IDLE
		return 'IDLE'
	except Exception as e:
		print('Error in get_ui_state:', e)
		return 'ERROR'

# --- FEEDBACK LOGIC ---
# You can add more feedback triggers here if needed

print('Listening for contract UI state changes...')
paid_time = None
auto_reset_done = False
virtual_idle = False
while True:
	try:
		state = get_ui_state()
		now = time.time()
		if virtual_idle:
			# Wait until contract leaves PAID before resuming normal logic
			if state != 'PAID':
				virtual_idle = False
				print(f'UI state changed: {state}')
				led_ref.set(state)
				last_status = state
		else:
			if state == 'PAID':
				if last_status != 'PAID':
					paid_time = now
					print(f'UI state changed: {state}')
					led_ref.set(state)
					last_status = state
					auto_reset_done = False
				elif paid_time and now - paid_time >= 5 and not auto_reset_done:
					print('Auto-resetting to IDLE after 5s of PAID')
					led_ref.set('IDLE')
					last_status = 'IDLE'
					paid_time = None
					auto_reset_done = True
					virtual_idle = True
			else:
				if state != last_status:
					print(f'UI state changed: {state}')
					led_ref.set(state)
					last_status = state
				paid_time = None
				auto_reset_done = False
		time.sleep(POLL_INTERVAL)
	except Exception as e:
		print('Error:', e)
		time.sleep(POLL_INTERVAL)
