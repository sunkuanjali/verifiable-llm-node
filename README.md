# verifiable-llm-node

FastAPI inference node serving `Qwen/Qwen2.5-0.5B-Instruct` on CPU via PyTorch and Transformers, paired with exact-key response caching and `secp256k1` ECDSA cryptographic receipts.

### Architecture & Guarantees
- **Open-Source Model Inference:** Runs `Qwen/Qwen2.5-0.5B-Instruct` locally on CPU and hashes the model ID plus parameter count into a 32-byte `modelHash`.
- **Exact Deterministic Caching:** Keys cached outputs by `SHA-256(normalized_prompt + max_new_tokens)` to prevent hash collisions across distinct prompts or token limits.
- **On-Chain Verification & Slashing:** Packs raw 32-byte `(modelHash, inputHash, outputHash)` digests signed with `secp256k1` ECDSA, verified by `InferenceVerifier.sol` (`0.01 ETH` minimum node stake and owner-controlled slashing).

### Local CPU Benchmark Results
- **Generation Speed:** `4.27 tokens/sec` (`24` generated tokens)
- **Uncached Inference Avg:** `6,545.56 ms`
- **Exact Cache Hit Avg:** `0.01 ms`
- **Node Signer Address:** `0x2c7536E3605D9C16a7a3D7b1898e529396a65c23`

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.py