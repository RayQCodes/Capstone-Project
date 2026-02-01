import time
from collections import defaultdict

class TokenBucket:
    def __init__(self, capacity=10, refill_rate=5):
        self.capacity = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.tokens = defaultdict(lambda: capacity)
        self.timestamp = defaultdict(lambda: time.time())

    def allow(self, key: str) -> bool:
        now = time.time()
        last = self.timestamp[key]
        # refill based on elapsed time
        self.tokens[key] = min(
            self.capacity, self.tokens[key] + (now - last) * self.refill_rate
        )
        self.timestamp[key] = now
        if self.tokens[key] >= 1:
            self.tokens[key] -= 1
            return True
        return False

# Tuned defaults (adjust as needed)
ingest_bucket = TokenBucket(capacity=20, refill_rate=5)   # POST /ingest
token_bucket  = TokenBucket(capacity=5,  refill_rate=0.5) # GET /token
