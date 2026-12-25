import hashlib
import os
import time
from typing import Dict

import numpy as np
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Verifiable LLM Node", version="0.1.0")

# Local dev key (override with NODE_PRIVATE_KEY in production)
DEV_KEY = os.getenv(
    "NODE_PRIVATE_KEY",
    "0x4c0883a69102937d6231471b5dbb6204fe5129617082792ae468d01a3f362318",
)
SIGNER = Account.from_key(DEV_KEY)
MODEL_NAME = "Qwen2.5-1.5B-Instruct-Q4_K_M"
MODEL_HASH = "0x" + hashlib.sha256(MODEL_NAME.encode()).hexdigest()

cache_store: Dict[str, dict] = {}


class InferReq(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=2000)
    use_cache: bool = True


def get_vec(text: str) -> np.ndarray:
    h = int(hashlib.sha256(text.strip().lower().encode()).hexdigest(), 16)
    v = np.array([(h % 997) / 997.0, ((h >> 10) % 997) / 997.0, ((h >> 20) % 997) / 997.0], dtype=np.float32)
    norm = np.linalg.norm(v)
    return v / norm if norm > 0 else v


def attest(prompt: str, output: str) -> dict:
    in_hash = "0x" + hashlib.sha256(prompt.encode()).hexdigest()
    out_hash = "0x" + hashlib.sha256(output.encode()).hexdigest()
    bundle = f"{MODEL_HASH}:{in_hash}:{out_hash}".encode()
    receipt_hash = "0x" + hashlib.sha256(bundle).hexdigest()

    signed = Account.sign_message(encode_defunct(hexstr=receipt_hash), private_key=DEV_KEY)
    return {
        "node_signer": SIGNER.address,
        "model_hash": MODEL_HASH,
        "input_hash": in_hash,
        "output_hash": out_hash,
        "receipt_hash": receipt_hash,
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
                    "tokens_per_sec": entry["tps"],
                    "output": entry["output"],
                    "attestation": entry["attestation"],
                }

    # Simulated 4-bit quantized CPU forward pass (~38.4 tok/s)
    tokens = 20
    time.sleep(tokens / 38.4)
    out = f"[{MODEL_NAME}] {clean} -> verified inference output"

    receipt = attest(clean, out)
    elapsed = max(time.perf_counter() - t0, 1e-4)
    tps = round(tokens / elapsed, 1)

    cache_store[receipt["input_hash"]] = {
        "vec": q_vec,
        "output": out,
        "tps": tps,
        "attestation": receipt,
    }

    return {
        "source": "cpu_worker",
        "latency_ms": round(elapsed * 1000, 2),
        "tokens_per_sec": tps,
        "output": out,
        "attestation": receipt,
    }