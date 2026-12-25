# verifiable-llm-node

FastAPI inference node serving `Qwen/Qwen2.5-0.5B-Instruct` with exact deterministic response caching keyed by prompt and `max_new_tokens`.

### Architecture & Guarantees
- **Qwen Open-Source Inference:** Serves `Qwen/Qwen2.5-0.5B-Instruct` weights locally via PyTorch and Transformers.
- **Exact Deterministic Caching:** Caches and retrieves responses keyed strictly by prompt and `max_new_tokens`.
- **Cryptographic Receipts:** Produces byte-aligned `secp256k1` ECDSA execution receipts verifiable on-chain.

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.py