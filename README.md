# verifiable-llm-node

Lightweight FastAPI inference node that pairs local quantized LLM execution with vector semantic caching and `secp256k1` ECDSA cryptographic receipts verifiable on Base Sepolia.

### Architecture & Design
Off-chain AI inference workers need a low-gas way to prove which model weights processed a prompt without posting large payloads on-chain. This node hashes `(modelHash, inputHash, outputHash)` with SHA-256, signs the receipt digest using `secp256k1`, and verifies the signature via `ecrecover` inside `contracts/InferenceVerifier.sol`.

### Local Benchmark Results
- **Throughput:** `37.6 tokens/sec` (`Qwen2.5-1.5B-Instruct-Q4_K_M`)
- **Uncached Inference Avg:** `531.29 ms`
- **Semantic Cache Hit Avg:** `0.48 ms` (`99.9%` latency reduction on repeated queries)
- **Node Signer Address:** `0x2c7536E3605D9C16a7a3D7b1898e529396a65c23`
- **Sample Receipt Hash:** `0x9a1470f03fb5edf8febf6d5fd8522ede1d53d0837fdba438c93d157c7280946c`

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.py