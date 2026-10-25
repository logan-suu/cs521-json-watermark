"""Grammar masking, pre-watermark entropy and optional KGW raw-logit bias."""


def sampling_step(scores, allowed, temperature, previous_token_id, watermark=None, entropy_threshold=None):
    import math
    import torch

    if entropy_threshold is not None and (not math.isfinite(entropy_threshold) or entropy_threshold < 0):
        raise ValueError("Entropy threshold must be finite and nonnegative")
    if scores.ndim != 2 or scores.shape[0] != 1:
        raise ValueError("Only single-sequence generation is supported")
    masked = torch.full_like(scores, float("-inf"))
    masked[0, allowed] = scores[0, allowed]
    finite = torch.isfinite(masked[0])
    if not finite.any():
        raise ValueError("No finite grammar continuation")
    logp = torch.log_softmax(masked[0].float() / temperature, dim=-1)
    entropy = -(logp[finite].exp() * logp[finite]).sum().item()
    step = {"entropy_nats": entropy, "allowed_token_count": int(finite.sum().item())}
    if watermark is not None:
        if scores.shape[-1] != watermark.vocab_size:
            raise ValueError("Watermark vocabulary differs from model logits")
        green = watermark.greenlist(previous_token_id)
        allowed_green = [token for token in allowed if token in green]
        green_count = int(finite[allowed_green].sum().item()) if allowed_green else 0
        green_mass = float(logp[allowed_green].exp().sum().item()) if allowed_green else 0.0
        gate_open = entropy_threshold is None or entropy > entropy_threshold
        # -inf remains -inf: the watermark never restores a grammar-illegal token.
        if gate_open:
            masked[0, allowed_green] += watermark.delta
        step.update(previous_token_id=previous_token_id, allowed_green_count=green_count,
                    green_probability_before_bias=green_mass,
                    watermark_gate_open=gate_open,
                    watermark_bias_applied=bool(gate_open and green_count and watermark.delta > 0),
                    watermark_effective=bool(gate_open and 0 < green_count < step["allowed_token_count"] and watermark.delta > 0))
    return masked, step
