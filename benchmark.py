import statistics
from fastapi.testclient import TestClient
from node import app

client = TestClient(app)
PROMPTS = [
    "Explain cryptographic attestation in one sentence.",
    "What is vector similarity caching?",
]

def run():
    cold_ms, warm_ms, tps_list = [], [], []
    last_receipt = None

    for p in PROMPTS:
        r = client.post("/v1/infer", json={"prompt": p, "max_new_tokens": 24, "use_cache": False}).json()
        cold_ms.append(r["latency_ms"])
        tps_list.append(r["tokens_per_sec"])
        last_receipt = r["attestation"]

    for _ in range(10):
        for p in PROMPTS:
            r = client.post("/v1/infer", json={"prompt": p, "max_new_tokens": 24, "use_cache": True}).json()
            warm_ms.append(r["latency_ms"])

    print(f"Real Qwen CPU Speed : {round(statistics.mean(tps_list), 2)} tokens/sec")
    print(f"Uncached Avg        : {round(statistics.mean(cold_ms), 2)} ms")
    print(f"Cached Avg          : {round(statistics.mean(warm_ms), 2)} ms")
    print(f"Node Signer         : {last_receipt['node_signer']}")
    print(f"Model Hash          : {last_receipt['model_hash']}")
    print(f"Receipt Hash        : {last_receipt['receipt_hash']}")

if __name__ == "__main__":
    run()