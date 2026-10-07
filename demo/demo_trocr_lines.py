# -*- coding: utf-8 -*-
"""Демо распознавания: фрагмент -> строки -> TrOCR. Запуск из корня репозитория:

    python demo/demo_trocr_lines.py dataset/images/crop21.jpg

Печатает найденные строки и распознанный текст, рядом показывает эталон из dataset/ground_truth.json.
Модель kazars24/trocr-base-handwritten-ru скачивается при первом запуске (~1,4 ГБ). Работает на CPU, но медленно.
Модель без дообучения: качество невысокое (см. README), это честная демонстрация, а не готовый продукт.
"""
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from PIL import Image
from line_pipeline import segment_lines_wide, join_lines


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    path = Path(sys.argv[1]); fid = path.stem
    img = Image.open(path).convert("RGB")
    lines = segment_lines_wide(img, fid)
    print(f"Файл {path.name}: найдено строк {len(lines)}")

    import torch
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    name = "kazars24/trocr-base-handwritten-ru"
    proc = TrOCRProcessor.from_pretrained(name)
    model = VisionEncoderDecoderModel.from_pretrained(name)
    model.config.decoder_start_token_id = proc.tokenizer.cls_token_id
    model.config.pad_token_id = proc.tokenizer.pad_token_id
    model.generation_config.decoder_start_token_id = proc.tokenizer.cls_token_id
    model.generation_config.pad_token_id = proc.tokenizer.pad_token_id
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(dev).eval()

    texts = []
    for i, ln in enumerate(lines):
        pv = proc(images=ln.convert("RGB"), return_tensors="pt").pixel_values.to(dev)
        with torch.no_grad():
            ids = model.generate(pv, max_length=64, num_beams=4)
        t = proc.batch_decode(ids, skip_special_tokens=True)[0].strip()
        texts.append(t)
        print(f"  строка {i + 1}: {t}")

    print("\nРаспознано:\n" + join_lines(texts))
    gt = json.loads((ROOT / "dataset" / "ground_truth.json").read_text(encoding="utf-8")).get(fid)
    if gt:
        print("\nЭталон (ground_truth.json):\n" + gt)


if __name__ == "__main__":
    main()
