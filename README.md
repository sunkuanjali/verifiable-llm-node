# verifiable-llm-node

FastAPI inference node serving `Qwen/Qwen2.5-0.5B-Instruct` on CPU via PyTorch and Transformers, paired with exact-key response caching and `secp256k1` ECDSA cryptographic receipts verified on Ethereum Sepolia.

### Live Testnet Deployment
- **Network:** Ethereum Sepolia (Chain ID `11155111`)
- **Contract Address:** `0x0d3Fd60aA7B13C35312712106c9b26B85D6d5079`
- **Etherscan Explorer:** [View on Sepolia Etherscan](https://etherscan.io)
- **Deployment TX:** `0x4bf50b9c8b013e1df028b25c4507e4bcb8e6ff750a8349c8e4f560ffcf69e1e3`

### Architecture & Guarantees
- **Open-Source Model Inference:** Runs `Qwen/Qwen2.5-0.5B-Instruct` locally on CPU and hashes the model ID plus parameter count into a 32-byte `modelHash`.
- **Exact Deterministic Caching:** Keys cached outputs by `SHA-256(normalized_prompt + max_new_tokens)` to prevent hash collisions across distinct prompts or token limits.
- **Staking, Timelocked Withdrawal & Slashing:** `InferenceVerifier.sol` enforces a `0.01 ETH` minimum node stake (`registerAndStake`), a 1-day withdrawal timelock (`requestWithdraw` / `withdraw`), assembly calldata `ecrecover` verification, and owner-controlled slashing (`slashInvalidNode`), verified by automated `pytest` + `py-solc-x` tests (`test_contract.py`).

### Local CPU Benchmark Results
- **Generation Speed:** `4.27 tokens/sec` (`24` generated tokens)
- **Uncached Inference Avg:** `6,545.56 ms`
- **Exact Cache Hit Avg:** `0.01 ms`
- **Node Signer Address:** `0x2c7536E3605D9C16a7a3D7b1898e529396a65c23`

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.py
python -m pytest -v