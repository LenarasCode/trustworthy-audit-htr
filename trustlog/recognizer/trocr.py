"""TrOCR adapter: batched line recognition with a per-line confidence score.

Confidence = exp(mean log-probability of the generated tokens) = geometric mean token probability.
Requires `pip install -r requirements-model.txt` (torch, transformers); the model downloads on first use.
"""
from PIL import Image

from .base import LineResult


class TrOCRRecognizer:
    def __init__(self, model_name: str = "kazars24/trocr-base-handwritten-ru", batch_size: int = 8,
                 max_new_tokens: int = 64, device: str | None = None, quantize: bool = False,
                 threads: int | None = None, revision: str | None = None):
        import torch
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
        self.torch = torch
        if threads:
            torch.set_num_threads(threads)
        # S-04: a pinned revision means a changed or tampered upload cannot silently change the model
        self.processor = TrOCRProcessor.from_pretrained(model_name, revision=revision)
        self.model = VisionEncoderDecoderModel.from_pretrained(model_name, revision=revision)
        # Defect D-01 (seen in the PoC-1 Colab log): the checkpoint's generation_config sets max_length=64, so
        # passing max_new_tokens printed a conflict warning on every batch. Clear max_length; max_new_tokens rules.
        self.model.generation_config.max_length = None
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device).eval()
        if quantize:
            if self.device != "cpu":
                raise ValueError("int8 dynamic quantization is for CPU inference")
            # PB-21: int8 weights for Linear layers (encoder and decoder); activations stay float
            self.model = torch.ao.quantization.quantize_dynamic(self.model, {torch.nn.Linear}, dtype=torch.qint8)
        self.batch_size = batch_size
        self.max_new_tokens = max_new_tokens
        self.version = f"trocr:{model_name}" + (":int8" if quantize else "")
        self.revision = revision

    def recognize(self, lines: list[Image.Image], context: dict | None = None) -> list[LineResult]:
        out: list[LineResult] = []
        for i in range(0, len(lines), self.batch_size):
            out.extend(self._batch([im.convert("RGB") for im in lines[i:i + self.batch_size]]))
        return out

    def _batch(self, images: list[Image.Image]) -> list[LineResult]:
        torch = self.torch
        pix = self.processor(images=images, return_tensors="pt").pixel_values.to(self.device)
        with torch.inference_mode():
            gen = self.model.generate(pix, max_new_tokens=self.max_new_tokens, num_beams=1,
                                      output_scores=True, return_dict_in_generate=True)
        texts = self.processor.batch_decode(gen.sequences, skip_special_tokens=True)
        # log-prob of each chosen token at each step
        logp = torch.stack([torch.log_softmax(s.float(), dim=-1) for s in gen.scores], dim=1)
        chosen = gen.sequences[:, 1:1 + logp.shape[1]]
        tok_lp = logp.gather(-1, chosen.unsqueeze(-1)).squeeze(-1)
        pad_id = self.processor.tokenizer.pad_token_id
        eos_id = self.model.generation_config.eos_token_id
        results = []
        self.last_token_counts = []
        for b in range(len(images)):
            mask = []
            for t in chosen[b].tolist():
                if t == pad_id:
                    break
                mask.append(True)
                if t == eos_id:
                    break
            n = max(1, len(mask))
            self.last_token_counts.append(len(mask))
            mean_lp = float(tok_lp[b, :n].mean())
            results.append(LineResult(texts[b].strip(), float(torch.exp(torch.tensor(mean_lp)))))
        return results
