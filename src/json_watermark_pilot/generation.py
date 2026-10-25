"""Grammar-constrained generation with pre-watermark entropy and optional KGW."""

import importlib.metadata
import platform
import time


class Generator:
    def __init__(self, model_name, revision, device, cache_dir, temperature, max_new_tokens):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data

        self.torch = torch
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else (
                "mps" if torch.backends.mps.is_available() else "cpu")
        if device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("MPS is not accessible in this process; use CPU or run with GPU access")
        self.device = device
        self.temperature, self.max_new_tokens = temperature, max_new_tokens
        kwargs = {"revision": revision, "cache_dir": str(cache_dir), "trust_remote_code": False}
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, **kwargs)
        # Qwen's BF16 weights can overflow in FP16 attention on Apple MPS.
        # The pilot uses BF16 on MPS, verified by a finite-logit prefill check.
        dtype = (torch.float32 if device == "cpu" else torch.bfloat16 if device == "mps"
                 else torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name, dtype=dtype, attn_implementation="eager", **kwargs).to(device).eval()
        self.tokenizer_data = build_token_enforcer_tokenizer_data(self.tokenizer)
        self.vocab_size = self.model.config.vocab_size
        self.provenance = {
            "model_id": model_name,
            "requested_revision": revision,
            "resolved_revision": getattr(self.model.config, "_commit_hash", None),
            "tokenizer_id": self.tokenizer.name_or_path,
            "device": device, "dtype": str(dtype),
            "model_vocab_size": self.vocab_size,
            "python_version": platform.python_version(),
            "packages": {p: importlib.metadata.version(p) for p in
                         ("torch", "transformers", "lm-format-enforcer", "jsonschema", "huggingface-hub",
                          "tokenizers", "numpy", "pydantic")},
        }

    def synchronize(self):
        if self.device.startswith("cuda"):
            self.torch.cuda.synchronize()
        elif self.device == "mps":
            self.torch.mps.synchronize()

    def generate(self, messages, schema, seed, watermark=None, entropy_threshold=None):
        from transformers import GenerationConfig, LogitsProcessor, LogitsProcessorList, set_seed
        from .grammar import constrained_prefix
        from .sampling import sampling_step

        torch = self.torch
        set_seed(seed)
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to(self.device)
        prefix_fn = constrained_prefix(self.tokenizer_data, schema)
        trace = []
        temperature = self.temperature

        class GrammarAndEntropy(LogitsProcessor):
            def __call__(self, input_ids, scores):
                allowed = prefix_fn(0, input_ids[0])
                masked, step = sampling_step(scores, allowed, temperature,
                                             int(input_ids[0, -1].item()), watermark, entropy_threshold)
                trace.append(step)
                return masked

        eos = self.tokenizer.eos_token_id
        config = GenerationConfig(
            do_sample=True, temperature=temperature, top_k=0, top_p=1.0,
            repetition_penalty=1.0, num_beams=1, max_new_tokens=self.max_new_tokens,
            eos_token_id=eos, pad_token_id=self.tokenizer.pad_token_id or eos,
        )
        self.synchronize()
        start = time.perf_counter()
        with torch.inference_mode():
            sequences = self.model.generate(**inputs, generation_config=config,
                                            logits_processor=LogitsProcessorList([GrammarAndEntropy()]))
        self.synchronize()
        seconds = time.perf_counter() - start
        prompt_tokens = inputs["input_ids"].shape[1]
        generated = sequences[0, prompt_tokens:].tolist()
        ended = bool(generated and generated[-1] == eos)
        text_tokens = generated[:-1] if ended else generated
        if len(trace) != len(generated):
            raise RuntimeError("Token trace length does not match generated tokens")
        for step, token_id in zip(trace, generated):
            step["token_id"] = token_id
            if watermark is not None:
                step["is_green"] = watermark.is_green(step["previous_token_id"], token_id)
        text_trace = trace[:-1] if ended else trace
        count = len(text_trace)
        result = {
            "output_text": self.tokenizer.decode(text_tokens, skip_special_tokens=False,
                                                   clean_up_tokenization_spaces=False),
            "token_ids": text_tokens, "generated_token_ids": generated,
            "num_tokens": len(text_tokens), "num_generated_tokens": len(generated),
            "num_prompt_tokens": prompt_tokens, "finish_reason": "eos" if ended else "length",
            "generation_seconds": seconds, "token_trace": trace,
            "entropy_summary": {
                "mean_nats": sum(t["entropy_nats"] for t in text_trace) / count if count else None,
                "singleton_support_fraction": sum(t["allowed_token_count"] == 1 for t in text_trace) / count
                if count else None,
                "definition": "after grammar mask and temperature; before watermark bias; excludes EOS",
            },
        }
        if watermark is not None:
            result["watermark_diagnostic"] = watermark.token_diagnostic(text_tokens)
            result["watermark_summary"] = {
                "gate_open_fraction": sum(t["watermark_gate_open"] for t in text_trace) / count if count else None,
                "bias_applied_fraction": sum(t["watermark_bias_applied"] for t in text_trace) / count if count else None,
                "effective_bias_fraction": sum(t["watermark_effective"] for t in text_trace) / count if count else None,
            }
        return result
