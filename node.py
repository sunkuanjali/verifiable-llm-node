import hashlib
import os
import time
from typing import Dict

import torch
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer

app = FastAPI(title="Verifiable LLM Node", version="1.1.0")

DEV_KEY = os.getenv(
    "NODE_PRIVATE_KEY",
    "0x4c0883a69102937d6231471b5dbb6204fe5129617082792ae468d01a3f362318",
)
SIGNER = Account.from_key(DEV_KEY)
MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"

print(f"Loading open-source weights: {MODEL_ID} on CPU...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.float32)
model.eval()

# Bind model ID and exact parameter count into a 32-byte digest
param_fingerprint = f"{MODEL_ID}:params={sum(p.numel() for p in model.parameters())}"
MODEL_HASH_BYTES = hashlib.sha256(param_fingerprint.encode("utf-8")).digest()

# Exact deterministic cache keyed by SHA-256(normalized_prompt + max_new_tokens)
cache_store: Dict[str, dict] = {}


class InferReq(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=1000)
    max_new_tokens: int = Field(default=24, ge=4, le=128)
    use_cache: bool = True


def make_cache_key(prompt: str, max_new_tokens: int) -> str:
    raw = f"{prompt.strip().lower()}::{max_new_tokens}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def attest(prompt: str, output: str) -> dict:
    in_bytes = hashlib.sha256(prompt.encode("utf-8")).digest()
    out_bytes = hashlib.sha256(output.encode("utf-8")).digest()

    # Byte-aligned with Solidity: sha256(abi.encodePacked(modelHash, inputHash, outputHash))
    receipt_bytes = hashlib.sha256(MODEL_HASH_BYTES + in_bytes + out_bytes).digest()
    signed = Account.sign_message(encode_defunct(primitive=receipt_bytes), private_key=DEV_KEY)
    return {
        "node_signer": SIGNER.address,
        "model_hash": "0x" + MODEL_HASH_BYTES.hex(),
        "input_hash": "0x" + in_bytes.hex(),
        "output_hash": "0x" + out_bytes.hex(),
        "receipt_hash": "0x" + receipt_bytes.hex(),
        "signature": "0x" + signed.signature.hex(),
    }


@app.get("/health")
def health():
    return {"status": "ok", "signer": SIGNER.address, "model": MODEL_ID}


@app.post("/v1/infer")
def infer(req: InferReq):
    t0 = time.perf_counter()
    clean = req.prompt.strip()
    if not clean:
        raise HTTPException(status_code=400, detail="empty prompt")

    cache_key = make_cache_key(clean, req.max_new_tokens)

    if req.use_cache and cache_key in cache_store:
        entry = cache_store[cache_key]
        return {
            "source": "exact_cache",
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "tokens_per_sec": entry["tps"],
            "output": entry["output"],
            "attestation": entry["attestation"],
        }

    inputs = tokenizer(clean, return_tensors="pt")
    with torch.no_grad():
        gen_ids = model.generate(
            **inputs,
            max_new_tokens=req.max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )

    new_tokens = gen_ids.shape[1] - inputs["input_ids"].shape[1]
    out_text = tokenizer.decode(gen_ids[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    elapsed_sec = max(time.perf_counter() - t0, 1e-4)
    tps = round(new_tokens / elapsed_sec, 2)
    receipt = attest(clean, out_text)

    cache_store[cache_key] = {
        "output": out_text,
        "tps": tps,
        "attestation": receipt,
    }

    return {
        "source": "qwen_cpu_inference",
        "latency_ms": round(elapsed_sec * 1000, 2),
        "tokens_per_sec": tps,
        "output": out_text,
        "attestation": receipt,
    }