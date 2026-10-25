"""Shared, model-free KGW partition and token diagnostic for generation/evaluation.

This uses the KGW soft-bias construction with a versioned portable partition;
it is not bit-compatible with the authors' torch.randperm/simple_1 partition.
"""

import hashlib
import hmac
import math
import random
from functools import lru_cache

PARTITION_VERSION = "kgw-hmac-sha256-python-sample-v1"
PILOT_KEY = "cs521-public-pilot-key-v1"


class KGW:
    def __init__(self, vocab_size, key=PILOT_KEY, gamma=0.25, delta=2.0):
        if not isinstance(vocab_size, int) or vocab_size < 2:
            raise ValueError("vocab_size must be an integer >= 2")
        if not key or not isinstance(key, str):
            raise ValueError("Watermark key must be a nonempty string")
        if not math.isfinite(gamma) or not 0 < gamma < 1:
            raise ValueError("gamma must be finite and between 0 and 1")
        if not math.isfinite(delta) or delta < 0:
            raise ValueError("delta must be finite and nonnegative")
        self.vocab_size, self.key = vocab_size, key
        self.gamma, self.delta = gamma, delta
        self.green_size = int(vocab_size * gamma)
        if not 0 < self.green_size < vocab_size:
            raise ValueError("gamma yields an empty green or red list")

    @property
    def descriptor(self):
        return {"partition_version": PARTITION_VERSION, "context_width": 1,
                "vocab_size": self.vocab_size, "gamma": self.gamma, "delta": self.delta,
                "green_size": self.green_size, "key_id": hashlib.sha256(self.key.encode()).hexdigest(),
                "bias_order": "grammar mask -> raw-logit delta -> temperature -> sampling",
                "diagnostic_policy": "output-only; exclude first token and EOS; unique bigrams"}

    @classmethod
    def from_descriptor(cls, descriptor, key=PILOT_KEY):
        if descriptor["partition_version"] != PARTITION_VERSION:
            raise ValueError("Unsupported watermark partition version")
        watermark = cls(descriptor["vocab_size"], key, descriptor["gamma"], descriptor["delta"])
        if watermark.descriptor != descriptor:
            raise ValueError("Watermark key or descriptor does not match")
        return watermark

    def _check_token(self, token_id):
        if type(token_id) is not int or not 0 <= token_id < self.vocab_size:
            raise ValueError("Token ID outside watermark vocabulary")

    @lru_cache(maxsize=128)
    def greenlist(self, previous_token_id):
        self._check_token(previous_token_id)
        message = (PARTITION_VERSION + ":" + str(previous_token_id)).encode("ascii")
        seed = int.from_bytes(hmac.new(self.key.encode(), message, hashlib.sha256).digest(), "big")
        # Private RNG: watermarking must not consume the model's sampling RNG.
        return frozenset(random.Random(seed).sample(range(self.vocab_size), self.green_size))

    def is_green(self, previous_token_id, token_id):
        self._check_token(token_id)
        return token_id in self.greenlist(previous_token_id)

    def token_diagnostic(self, output_token_ids):
        """Counts only: no calibrated detector, threshold, p-value or TPR/FPR."""
        for token in output_token_ids:
            self._check_token(token)
        pairs = set(zip(output_token_ids, output_token_ids[1:]))
        green = sum(self.is_green(previous, token) for previous, token in pairs)
        return {"unique_bigrams_scored": len(pairs), "green_bigrams": green,
                "green_fraction": green / len(pairs) if pairs else None}
