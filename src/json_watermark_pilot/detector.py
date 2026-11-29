"""Text-side KGW detector: retokenize received text, then score green bigrams.

The scoring core is model-free and uses only the shared partition in
``watermark.py``. A tokenizer is needed only to turn received text into token
IDs; ``load_text_encoder`` loads it lazily so tests run without Transformers.

Detection rule ``kgw-text-zscore-v1`` (development; not yet frozen):

* Tokenize the complete received text with ``add_special_tokens=False``.
  Generation token traces are never used: generated and retokenized boundaries
  can differ (see Issue #9: 5/20 green on text versus 6/20 on the trace).
* Score each distinct adjacent token pair once (the KGW "ignore repeated
  bigrams" policy). The first token has no in-text context and is not scored.
* Report ``z = (G - gamma*T) / sqrt(gamma*(1-gamma)*T)`` and the exact one-sided
  binomial tail ``P[Bin(T, gamma) >= G]``. ``T == 0`` gives ``z = None``.

These are raw statistics. Thresholds must be chosen on calibration data only
(see ``stats.py``); nothing here is a calibrated detection decision.
"""

import difflib
import hashlib
import json
import math

from .watermark import KGW, PILOT_KEY

DETECTOR_VERSION = "kgw-text-zscore-v1"
TOKENIZATION_POLICY = "full received text; add_special_tokens=False; no generation traces"
REPEAT_POLICY = "distinct adjacent pairs; first token unscored"
SERIALIZATIONS = ("compact", "indent2", "sort_keys")


def binomial_tail(green, total, gamma):
    """Exact P[X >= green] for X ~ Binomial(total, gamma)."""
    if total == 0:
        return 1.0
    return min(1.0, sum(math.comb(total, k) * gamma ** k * (1 - gamma) ** (total - k)
                        for k in range(green, total + 1)))


def score_token_ids(token_ids, watermark):
    counts = watermark.token_diagnostic(list(token_ids))
    total, green, gamma = counts["unique_bigrams_scored"], counts["green_bigrams"], watermark.gamma
    z = (green - gamma * total) / math.sqrt(gamma * (1 - gamma) * total) if total else None
    return {"num_tokens": len(token_ids), "scored_pairs": total, "green_pairs": green,
            "green_fraction": counts["green_fraction"], "z_score": z,
            "p_value": binomial_tail(green, total, gamma)}


def load_text_encoder(model_id, revision, cache_dir=None):
    """Return (encode, decode) for the pinned tokenizer; needs only `transformers`."""
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision, cache_dir=cache_dir,
                                              trust_remote_code=False)

    def encode(text):
        return tokenizer(text, add_special_tokens=False)["input_ids"]

    def decode(token_ids):
        return tokenizer.decode(token_ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

    return encode, decode


class TextDetector:
    """Score received text with a fixed key, partition and tokenizer.

    The same detector instance (and therefore identical settings) must score
    watermarked and unwatermarked outputs alike. ``delta`` and the entropy gate
    are generation settings and do not affect detection.
    """

    def __init__(self, encode, watermark, decode=None):
        self.encode, self.decode, self.watermark = encode, decode, watermark

    @classmethod
    def for_partition(cls, encode, vocab_size, key=PILOT_KEY, gamma=0.25, decode=None):
        return cls(encode, KGW(vocab_size, key, gamma, 0.0), decode)

    @property
    def descriptor(self):
        wm = self.watermark.descriptor
        return {"detector_version": DETECTOR_VERSION, "tokenization": TOKENIZATION_POLICY,
                "repeat_policy": REPEAT_POLICY, "partition_version": wm["partition_version"],
                "context_width": wm["context_width"], "vocab_size": wm["vocab_size"],
                "gamma": wm["gamma"], "green_size": wm["green_size"], "key_id": wm["key_id"]}

    def check_compatible(self, generation_descriptor):
        """Reject a watermarked run whose partition differs from this detector's."""
        mine = self.descriptor
        for field in ("partition_version", "context_width", "vocab_size", "gamma", "green_size", "key_id"):
            if generation_descriptor[field] != mine[field]:
                raise ValueError("Detector/generation mismatch in " + field)

    def tokenize(self, text):
        token_ids = list(self.encode(text))
        if self.decode is not None and self.decode(token_ids) != text:
            raise ValueError("Tokenizer does not round-trip the received text")
        return token_ids

    def score_text(self, text):
        token_ids = self.tokenize(text)
        return dict(score_token_ids(token_ids, self.watermark), token_ids=token_ids)


def reserialize(text, mode):
    """Data-preserving JSON reserialization; returns None when ``text`` does not parse."""
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    if mode == "compact":
        out = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    elif mode == "indent2":
        out = json.dumps(value, ensure_ascii=False, indent=2)
    elif mode == "sort_keys":
        out = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    else:
        raise ValueError("Unknown serialization: " + str(mode))
    if json.loads(out) != value:
        raise AssertionError("Reserialization changed parsed data")
    return out


def token_change_fraction(original, transformed):
    """Fraction of original tokens outside the longest matching blocks."""
    if not original:
        return 0.0 if not transformed else 1.0
    matcher = difflib.SequenceMatcher(a=original, b=transformed, autojunk=False)
    return 1 - sum(block.size for block in matcher.get_matching_blocks()) / len(original)


def text_sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
