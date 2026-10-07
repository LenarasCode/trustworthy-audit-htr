# -*- coding: utf-8 -*-
"""
Сравнение Tesseract vs pretrained Cyrillic TrOCR на 27 реальных
рукописных фрагментах геологической документации.

ПЕРЕД ЗАПУСКОМ (один раз):
    pip install transformers torch pillow python-Levenshtein pytesseract

    Также должен быть установлен Tesseract OCR с русским языковым пакетом:
      Windows: https://github.com/UB-Mannheim/tesseract/wiki (при установке
                отметьте галочку "Russian" в списке языков)
      Mac:     brew install tesseract tesseract-lang
      Linux:   sudo apt install tesseract-ocr tesseract-ocr-rus

ЗАПУСК:
    python run_htr_comparison.py

Результат сохранится в results.json и выведется в консоль в виде таблицы,
готовой для вставки в статью (Table II).
"""

import json
import re
import statistics
from pathlib import Path

import Levenshtein as lev
import numpy as np
import pytesseract
from PIL import Image
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks


def segment_lines(img, margin_frac=0.05, smooth_size=5, min_distance=20,
                   prominence=12, pad=4):
    """Splits a multi-line paragraph image into approximate single-line
    crops using a horizontal ink-density profile. TrOCR (like most HTR
    transformer models) is trained on single text lines, not paragraphs,
    so feeding it a whole paragraph at once produces near-empty garbage
    output. This is a lightweight, unsupervised line segmenter — not
    perfect, but far closer to the model's expected input distribution
    than a raw multi-line crop."""
    gray = img.convert("L")
    arr = np.array(gray)
    h, w = arr.shape
    margin = int(w * margin_frac)
    core = arr[:, margin: w - margin]
    dark = (core < 160).astype(float)
    row_sums = dark.sum(axis=1)
    smooth = uniform_filter1d(row_sums, size=smooth_size)
    inv = smooth.max() - smooth
    valleys, _ = find_peaks(inv, distance=min_distance, prominence=prominence)
    boundaries = [0] + list(valleys) + [h]

    crops = []
    for i in range(len(boundaries) - 1):
        y0, y1 = boundaries[i], boundaries[i + 1]
        if y1 - y0 < 8:
            continue
        y0p, y1p = max(0, y0 - pad), min(h, y1 + pad)
        crops.append(img.crop((0, y0p, w, y1p)))
    return crops if crops else [img]

BASE_DIR = Path(__file__).parent
IMAGES_DIR = BASE_DIR.parent / "dataset" / "images"
GT_PATH = BASE_DIR.parent / "dataset" / "ground_truth.json"


def normalize(s: str) -> str:
    s = s.replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def word_levenshtein(a, b):
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[n][m]


def cer_wer(ref: str, hyp: str):
    ref_n, hyp_n = normalize(ref), normalize(hyp)
    cer = lev.distance(ref_n, hyp_n) / max(len(ref_n), 1)
    ref_w, hyp_w = ref_n.split(), hyp_n.split()
    wer = word_levenshtein(ref_w, hyp_w) / max(len(ref_w), 1)
    return cer, wer


def run_tesseract(img_path: Path) -> str:
    im = Image.open(img_path)
    return pytesseract.image_to_string(im, lang="rus+eng", config="--oem 3 --psm 6")


def load_trocr():
    """Loads the pretrained Cyrillic handwriting TrOCR model (downloads ~1.4GB on first run)."""
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    import torch

    model_name = "kazars24/trocr-base-handwritten-ru"
    print(f"Loading {model_name} (first run downloads the model, may take a few minutes)...")
    processor = TrOCRProcessor.from_pretrained(model_name)
    model = VisionEncoderDecoderModel.from_pretrained(model_name)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    return processor, model, device


def run_trocr(img_path: Path, processor, model, device) -> str:
    """TrOCR is a line-level model: feeding it a whole multi-line paragraph
    produces near-empty garbage. We first split the fragment into
    approximate single-line crops (segment_lines) and run TrOCR on each
    line separately, then join the per-line outputs into one string."""
    import torch

    full_image = Image.open(img_path).convert("RGB")
    line_images = segment_lines(full_image)

    line_texts = []
    for line_img in line_images:
        pixel_values = processor(images=line_img, return_tensors="pt").pixel_values.to(device)
        with torch.no_grad():
            generated_ids = model.generate(pixel_values, max_length=128)
        line_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        line_texts.append(line_text)

    return " ".join(t.strip() for t in line_texts if t.strip())


def main():
    ground_truth = json.loads(GT_PATH.read_text(encoding="utf-8"))
    fragment_ids = sorted(ground_truth.keys())
    print(f"Loaded {len(fragment_ids)} ground-truth fragments.\n")

    print("=== Loading pretrained TrOCR model ===")
    processor, model, device = load_trocr()
    print(f"Model loaded on device: {device}\n")

    results = {"tesseract": {}, "trocr": {}}

    print("=== Running Tesseract (baseline) ===")
    for fid in fragment_ids:
        img_path = IMAGES_DIR / f"{fid}.jpg"
        hyp = run_tesseract(img_path)
        cer, wer = cer_wer(ground_truth[fid], hyp)
        results["tesseract"][fid] = {"hyp": hyp, "cer": cer, "wer": wer}
        print(f"  {fid}: CER={cer:.2f}  WER={wer:.2f}")

    print("\n=== Running pretrained TrOCR ===")
    for fid in fragment_ids:
        img_path = IMAGES_DIR / f"{fid}.jpg"
        hyp = run_trocr(img_path, processor, model, device)
        cer, wer = cer_wer(ground_truth[fid], hyp)
        results["trocr"][fid] = {"hyp": hyp, "cer": cer, "wer": wer}
        print(f"  {fid}: CER={cer:.2f}  WER={wer:.2f}")

    # summary
    def summarize(model_key):
        cers = [v["cer"] for v in results[model_key].values()]
        wers = [v["wer"] for v in results[model_key].values()]
        return {
            "n": len(cers),
            "mean_cer": sum(cers) / len(cers),
            "mean_wer": sum(wers) / len(wers),
            "best_cer": min(cers),
            "worst_cer": max(cers),
            "median_cer": statistics.median(cers),
        }

    summary = {"tesseract": summarize("tesseract"), "trocr": summarize("trocr")}

    print("\n=== SUMMARY (Table II) ===")
    print(f"{'Model':<25}{'N':<5}{'Mean CER':<10}{'Mean WER':<10}{'Best CER':<10}{'Worst CER':<10}")
    for key, label in [("tesseract", "Tesseract 5 (baseline)"), ("trocr", "Cyrillic TrOCR (pretrained)")]:
        s = summary[key]
        print(f"{label:<25}{s['n']:<5}{s['mean_cer']:<10.2f}{s['mean_wer']:<10.2f}{s['best_cer']:<10.2f}{s['worst_cer']:<10.2f}")

    out = {"per_fragment": results, "summary": summary}
    (BASE_DIR / "results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nSaved detailed results to results.json")
    print("Please send this file back so the numbers can be inserted into the paper.")


if __name__ == "__main__":
    main()
