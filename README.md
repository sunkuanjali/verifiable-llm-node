# verifiable-llm-node

FastAPI inference node serving open-source `Qwen/Qwen2.5-0.5B-Instruct` weights via PyTorch and Hugging Face Transformers, paired with vector semantic caching and byte-aligned `secp256k1` ECDSA execution receipts verifiable on-chain.

### Architecture & Guarantees
- **Real Open-Source Inference:** Loads `Qwen/Qwen2.5-0.5B-Instruct` (`988 MB` safetensors) on CPU and binds the model ID plus parameter count (`Model Hash: 0x6975a978...2b8da`) into every cryptographic receipt.
- **Byte-Aligned Hashing:** Packs raw 32-byte `(modelHash, inputHash, outputHash)` digests via SHA-256 to match `abi.encodePacked` inside `InferenceVerifier.sol`.
- **Staking & Slashing Mechanism:** `InferenceVerifier.sol` enforces a `0.01 ETH` minimum node bond (`registerAndStake`) and slashes malicious operators (`slashInvalidNode`) alongside `ecrecover` signature verification.

### Local Benchmark Results (`Qwen/Qwen2.5-0.5B-Instruct` on CPU)
- **Generation Throughput:** `6.06 tokens/sec` (`torch 2.16.0`, `transformers 5.27.1`)
- **Uncached Inference Avg:** `4,014.58 ms` (`24` new tokens)
- **Semantic Cache Hit Avg:** `0.40 ms`
- **Node Signer Address:** `0x2c7536E3605D9C16a7a3D7b1898e529396a65c23`
- **Model Weights Hash:** `0x6975a97881d556aca7e886609053fc25e422edafa6049334101ac241ce72b8da`
- **Sample Receipt Hash:** `0x112c7620cfb20efc31dcd5d69fda5b803ac781ad206fb833fa85495952d544cd`

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.py