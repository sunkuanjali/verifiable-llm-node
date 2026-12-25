# verifiable-llm-node

FastAPI inference node prototype pairing local compute execution with vector semantic caching and byte-aligned `secp256k1` ECDSA execution receipts verifiable on-chain.

### Architecture & Status
- **Status:** Functional cryptographic attestation prototype (uses a lightweight local NumPy matrix-projection kernel for deterministic CPU benchmarking; modularized for pluggable GGUF/llama.cpp weights).
- **Byte-Aligned Hashing:** Packs raw 32-byte `(modelHash, inputHash, outputHash)` digests via SHA-256 to match `abi.encodePacked` inside `contracts/InferenceVerifier.sol`.
- - **Staking & Slashing Mechanism:** `InferenceVerifier.sol` enforces a `0.01 ETH` minimum node bond (`registerAndStake`) and slashes malicious operators (`slashInvalidNode`) alongside `ecrecover` signature verification.

### Local Benchmark Results
- **Uncached Compute Avg:** `104.83 ms`
- **Semantic Cache Hit Avg:** `0.05 ms`
- **Node Signer Address:** `0x2c7536E3605D9C16a7a3D7b1898e529396a65c23`
- **Sample Receipt Hash:** `0x1b830ded7ae448fe0a29566208cfd26d24f781c9a32324ce1d3577b1a62ee3a6`

### Run Locally
```bash
python -m pip install -r requirements.txt
python benchmark.pyAuthorized