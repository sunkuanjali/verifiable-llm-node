import os
import sys
import solcx
from web3 import Web3

PRIVATE_KEY = os.getenv("DEPLOYER_KEY", "").strip()
if not PRIVATE_KEY:
    sys.exit("Error: set $env:DEPLOYER_KEY in terminal first")

RPC_URL = "https://ethereum-sepolia-rpc.publicnode.com"
w3 = Web3(Web3.HTTPProvider(RPC_URL))
account = w3.eth.account.from_key(PRIVATE_KEY)
balance = w3.from_wei(w3.eth.get_balance(account.address), "ether")
print(f"Deployer: {account.address} | Sepolia Balance: {balance} ETH")

solcx.install_solc("0.8.20", show_progress=False)
with open("InferenceVerifier.sol", "r", encoding="utf-8") as f:
    source = f.read()

compiled = solcx.compile_source(source, output_values=["abi", "bin"], solc_version="0.8.20")
artifact = next(iter(compiled.values()))

Contract = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bin"])
tx = Contract.constructor().build_transaction({
    "from": account.address,
    "nonce": w3.eth.get_transaction_count(account.address),
    "gas": 1_500_000,
    "maxFeePerGas": w3.to_wei("15", "gwei"),
    "maxPriorityFeePerGas": w3.to_wei("1.5", "gwei"),
    "chainId": 11155111,
})

signed_tx = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
print(f"Deploying... TX Hash: 0x{tx_hash.hex()}")

receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
print(f"SUCCESS! Contract Address: {receipt.contractAddress}")
print(f"Etherscan URL: https://sepolia.etherscan.io/{receipt.contractAddress}")