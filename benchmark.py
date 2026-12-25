import statistics
from fastapi.testclient import TestClient
from node import app

client = TestClient(app)
PROMPTS = [
    "Prove off-chain inference via ECDSA",
    "Semantic cache hit latency benchmark",
    "Verify ecrecover calldata gas cost",
]

def run():
    cold, warm = [], []
    last_receipt = None
    for p in PROMPTS:
        r = client.post("/v1/infer", json={"prompt": p, "use_cache": False}).json()
        cold.append(r["latency_ms"])
        last_receipt = r["attestation"]

    for _ in range(15):
        for p in PROMPTS:
            r = client.post("/v1/infer", json={"prompt": p, "use_cache": True}).json()
            warm.append(r["latency_ms"])

    c_avg = round(statistics.mean(cold), 2)
    w_avg = round(statistics.mean(warm), 2)
    print(f"Uncached Avg : {c_avg} ms")
    print(f"Cached Avg   : {w_avg} ms")
    print(f"Node Signer  : {last_receipt['node_signer']}")
    print(f"Receipt Hash : {last_receipt['receipt_hash']}")
    print(f"Signature    : {last_receipt['signature']}")

if __name__ == "__main__":
    run()