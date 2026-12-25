import statistics
from fastapi.testclient import TestClient
from node import app

client = TestClient(app)
PROMPTS = [
    "Prove off-chain LLM inference via ECDSA",
    "Semantic cache hit latency benchmark",
    "Verify ecrecover calldata gas cost",
]

def run():
    cold, warm, tps = [], [], []
    last_receipt = None

    for p in PROMPTS:
        r = client.post("/v1/infer", json={"prompt": p, "use_cache": False}).json()
        cold.append(r["latency_ms"])
        tps.append(r["tokens_per_sec"])
        last_receipt = r["attestation"]

    for _ in range(15):
        for p in PROMPTS:
            r = client.post("/v1/infer", json={"prompt": p, "use_cache": True}).json()
            warm.append(r["latency_ms"])

    c_avg = round(statistics.mean(cold), 2)
    w_avg = round(statistics.mean(warm), 2)
    drop = round(((c_avg - w_avg) / c_avg) * 100, 1)

    print(f"CPU Throughput : {round(statistics.mean(tps), 1)} tokens/sec")
    print(f"Uncached Avg   : {c_avg} ms")
    print(f"Cached Avg     : {w_avg} ms ({drop}% latency reduction)")
    print(f"Node Signer    : {last_receipt['node_signer']}")
    print(f"Receipt Hash   : {last_receipt['receipt_hash']}")

if __name__ == "__main__":
    run()