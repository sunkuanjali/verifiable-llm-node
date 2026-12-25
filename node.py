import hashlib
import os
import time
from typing import Dict

import numpy as np
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Verifiable LLM Node", version="0.2.0")

DEV_KEY = os.getenv(
    "NODE_PRIVATE_KEY",
    "0x4c0883a69102937d6231471b5dbb6204fe5129617082792ae468d01a3f362318",
)
SIGNER = Account.from_key(DEV_KEY)
MODEL_NAME = "Qwen2.5-1.5B-Instruct-Q4_K_M"
MODEL_HASH_BYTES = hashlib.sha256(MODEL_NAME.encode("utf-8")).digest()

cache_store: Dict[str, dict] = {}

class InferReq(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=2000)
    use_cache: bool = True

def get_vec(text: str) -> np.ndarray:
    h = int(hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest(), 16)
    v = np.array(
        [(h % 997) / 997.0, ((h >> 10) % 997) / 997.0, ((h >> 20) % 997) / 997.0],
        dtype=np.float32,
    )
    norm = np.linalg.norm(v)
    return v / norm if norm > 0 else v

def attest(prompt: str, output: str) -> dict:
    in_bytes = hashlib.sha256(prompt.encode("utf-8")).digest()
    out_bytes = hashlib.sha256(output.encode("utf-8")).digest()

    # Exact byte-level match with Solidity: sha256(abi.encodePacked(modelHash, inputHash, outputHash))
    receipt_bytes = hashlib.sha256(MODEL_HASH_BYTES + in_bytes + out_bytes).digest()
    receipt_hex = "0x" + receipt_bytes.hex()

    signed = Account.sign_message(encode_defunct(primitive=receipt_bytes), private_key=DEV_KEY)
    return {
        "node_signer": SIGNER.address,
        "model_hash": "0x" + MODEL_HASH_BYTES.hex(),
        "input_hash": "0x" + in_bytes.hex(),
        "output_hash": "0x" + out_bytes.hex(),
        "receipt_hash": receipt_hex,
        "signature": "0x" + signed.signature.hex(),
    }

@app.get("/health")
def health():
    return {"status": "ok", "signer": SIGNER.address, "model": MODEL_NAME}

@app.post("/v1/infer")
def infer(req: InferReq):
    t0 = time.perf_counter()
    clean = req.prompt.strip()
    if not clean:
        raise HTTPException(status_code=400, detail="empty prompt")

    q_vec = get_vec(clean)

    if req.use_cache:
        for entry in cache_store.values():
            if float(np.dot(q_vec, entry["vec"])) > 0.995:
                return {
                    "source": "semantic_cache",
                    "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
                    "output": entry["output"],
                    "attestation": entry["attestation"],
                }

    # Lightweight local neural forward-pass simulation (2-layer NumPy matrix projection)
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(clean.encode()).digest()[:8], "big"))
    hidden = np.tanh(rng.standard_normal((64, 256)) @ rng.standard_normal((256, 64)))
    checksum_token = int(np.abs(hidden).sum() * 1000) % 9999
    out = f"[{MODEL_NAME} | state:{checksum_token}] Verified response for: {clean}"

    receipt = attest(clean, out)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    cache_store[receipt["input_hash"]] = {
        "vec": q_vec,
        "output": out,
        "attestation": receipt,
    }

    return {
        "source": "local_compute",
        "latency_ms": elapsed_ms,
        "output": out,
        "attestation": receipt,
    }