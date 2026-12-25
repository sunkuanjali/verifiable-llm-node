import hashlib
import solcx
from eth_account import Account
from eth_account.messages import encode_defunct

solcx.install_solc("0.8.20", show_progress=False)


def compile_verifier():
    with open("InferenceVerifier.sol", "r", encoding="utf-8") as f:
        source = f.read()
    compiled = solcx.compile_source(source, output_values=["abi", "bin"], solc_version="0.8.20")
    return next(iter(compiled.values()))


def test_solidity_compiles_with_staking_withdrawal_and_slashing():
    artifact = compile_verifier()
    assert len(artifact["bin"]) > 100
    fn_names = {item["name"] for item in artifact["abi"] if item.get("type") == "function"}
    expected = {"registerAndStake", "requestWithdraw", "withdraw", "verifyReceipt", "slashInvalidNode"}
    assert expected.issubset(fn_names)


def test_byte_aligned_ecdsa_receipt_recovery():
    node = Account.create()
    attacker = Account.create()

    m_h = hashlib.sha256(b"Qwen/Qwen2.5-0.5B-Instruct").digest()
    i_h = hashlib.sha256(b"test prompt").digest()
    o_h = hashlib.sha256(b"test output").digest()

    # Exact 96-byte packed SHA-256 matching Solidity sha256(abi.encodePacked(modelHash, inputHash, outputHash))
    receipt_bytes = hashlib.sha256(m_h + i_h + o_h).digest()
    msg = encode_defunct(primitive=receipt_bytes)

    valid_sig = Account.sign_message(msg, private_key=node.key)
    assert len(valid_sig.signature) == 65
    assert Account.recover_message(msg, signature=valid_sig.signature) == node.address

    wrong_sig = Account.sign_message(msg, private_key=attacker.key)
    assert Account.recover_message(msg, signature=wrong_sig.signature) != node.address