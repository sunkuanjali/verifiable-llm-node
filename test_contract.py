import hashlib
import pytest
import solcx
from eth_account import Account
from eth_account.messages import encode_defunct
from eth_tester import EthereumTester, PyEVMBackend

solcx.install_solc("0.8.20", show_progress=False)

with open("InferenceVerifier.sol", "r", encoding="utf-8") as f:
    SOURCE = f.read()

COMPILED = solcx.compile_source(SOURCE, output_values=["abi", "bin"], solc_version="0.8.20")
CONTRACT_INTERFACE = next(iter(COMPILED.values()))
ABI = CONTRACT_INTERFACE["abi"]
BYTECODE = CONTRACT_INTERFACE["bin"]


def make_signed_receipt(priv_key: str, model_h: bytes, in_h: bytes, out_h: bytes) -> bytes:
    receipt_bytes = hashlib.sha256(model_h + in_h + out_h).digest()
    signed = Account.sign_message(encode_defunct(primitive=receipt_bytes), private_key=priv_key)
    return signed.signature


@pytest.fixture
def env():
    tester = EthereumTester(backend=PyEVMBackend())
    owner = tester.get_accounts()[0]
    node_acct = Account.create()
    attacker_acct = Account.create()

    # Fund test accounts
    tester.send_transaction({"from": owner, "to": node_acct.address, "value": 10**18, "gas": 21000})
    tester.send_transaction({"from": owner, "to": attacker_acct.address, "value": 10**18, "gas": 21000})

    # Deploy InferenceVerifier
    tx_hash = tester.send_transaction({"from": owner, "data": BYTECODE, "gas": 3_000_000})
    contract_addr = tester.get_transaction_receipt(tx_hash)["contract_address"]
    return tester, owner, node_acct, attacker_acct, contract_addr


def encode_call(fn_name: str, args: list) -> bytes:
    from web3 import Web3
    w3 = Web3()
    c = w3.eth.contract(abi=ABI)
    return c.encode_abi(fn_name, args=args)


def test_valid_signature_with_stake(env):
    tester, owner, node_acct, _, addr = env
    # Stake 0.01 ETH
    tester.send_raw_transaction(
        Account.sign_transaction(
            {
                "to": addr,
                "value": 10**16,
                "gas": 200_000,
                "gasPrice": 10**9,
                "nonce": tester.get_transaction_count(node_acct.address),
                "data": encode_call("registerAndStake", []),
            },
            node_acct.key,
        ).raw_transaction
    )

    m_h, i_h, o_h = hashlib.sha256(b"m").digest(), hashlib.sha256(b"i").digest(), hashlib.sha256(b"o").digest()
    sig = make_signed_receipt(node_acct.key.hex(), m_h, i_h, o_h)

    tx = tester.send_transaction({
        "from": owner,
        "to": addr,
        "gas": 300_000,
        "data": encode_call("verifyReceipt", [m_h, i_h, o_h, sig]),
    })
    receipt = tester.get_transaction_receipt(tx)
    assert receipt["status"] == 1


def test_rejects_low_or_zero_stake(env):
    tester, owner, _, unstaked_acct, addr = env
    m_h, i_h, o_h = hashlib.sha256(b"m").digest(), hashlib.sha256(b"i").digest(), hashlib.sha256(b"o").digest()
    sig = make_signed_receipt(unstaked_acct.key.hex(), m_h, i_h, o_h)

    with pytest.raises(Exception):
        tester.send_transaction({
            "from": owner,
            "to": addr,
            "gas": 300_000,
            "data": encode_call("verifyReceipt", [m_h, i_h, o_h, sig]),
        })


def test_rejects_wrong_signer_and_slashes_malicious_node(env):
    tester, owner, node_acct, attacker_acct, addr = env
    # Node stakes 0.01 ETH
    tester.send_raw_transaction(
        Account.sign_transaction(
            {
                "to": addr,
                "value": 10**16,
                "gas": 200_000,
                "gasPrice": 10**9,
                "nonce": tester.get_transaction_count(node_acct.address),
                "data": encode_call("registerAndStake", []),
            },
            node_acct.key,
        ).raw_transaction
    )

    # Attacker signs receipt (not staked -> reverts)
    m_h, i_h, o_h = hashlib.sha256(b"m").digest(), hashlib.sha256(b"i").digest(), hashlib.sha256(b"o").digest()
    bad_sig = make_signed_receipt(attacker_acct.key.hex(), m_h, i_h, o_h)
    with pytest.raises(Exception):
        tester.send_transaction({
            "from": owner,
            "to": addr,
            "gas": 300_000,
            "data": encode_call("verifyReceipt", [m_h, i_h, o_h, bad_sig]),
        })

    # Owner slashes malicious staked node
    fraud_hash = hashlib.sha256(m_h + i_h + o_h).digest()
    slash_tx = tester.send_transaction({
        "from": owner,
        "to": addr,
        "gas": 200_000,
        "data": encode_call("slashInvalidNode", [node_acct.address, fraud_hash]),
    })
    assert tester.get_transaction_receipt(slash_tx)["status"] == 1