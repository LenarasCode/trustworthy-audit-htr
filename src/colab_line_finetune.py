# GeoHTR-RF: построчное дообучение TrOCR (одна ячейка Colab). Все функции вставлены ниже.
import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

COL_WIDTH = 874          # px; measured on the 27 fragments (text column width)
RULE_SEARCH = (1100, 1400)
FIXED_RULE_X = {"crop12": 1285}   # rule line too faint/slanted for auto-detect

def find_rule_x(gray: np.ndarray) -> int:
    cf = uniform_filter1d((gray < 170).mean(axis=0), 7)
    lo, hi = RULE_SEARCH
    return int(np.arange(lo, hi)[np.argmax(cf[lo:hi])])

def crop_text_column(img: Image.Image, fid: str = None) -> Image.Image:
    g = img.convert("L")
    a = np.array(g)
    x = FIXED_RULE_X.get(fid) or find_rule_x(a)
    left = max(0, x - COL_WIDTH - 6)
    right = x - 6
    return g.crop((left, 0, right, g.height))

def segment_lines(col: Image.Image, min_dist=38, prominence=10, min_h=30, pad=6):
    a = np.array(col.convert("L"))
    h = a.shape[0]
    rs = uniform_filter1d((a < 150).astype(float).sum(axis=1), 9)
    valleys, _ = find_peaks(rs.max() - rs, distance=min_dist, prominence=prominence)
    b = [0] + list(valleys) + [h]
    out = []
    for i in range(len(b) - 1):
        y0, y1 = b[i], b[i + 1]
        if y1 - y0 < min_h:
            continue
        out.append(col.crop((0, max(0, y0 - pad), col.width, min(h, y1 + pad))))
    return out or [col]

def join_lines(texts):
    res = ""
    for t in texts:
        t = t.strip()
        if not t:
            continue
        if res and not res.endswith("-"):
            res += " "
        res += t
    return res

OVERFLOW = 45    # px right of the rule: keeps ordinary overflow tails, stops before the margin-notes column (starts ~ +35..+60)

def crop_text_column_wide(img: Image.Image, fid: str = None, overflow: int = OVERFLOW):
    g = img.convert("L")
    a = np.array(g)
    x = FIXED_RULE_X.get(fid) or find_rule_x(a)
    left = max(0, x - COL_WIDTH - 6)
    right = min(g.width, x + overflow)
    col = g.crop((left, 0, right, g.height))
    arr = np.array(col)
    rx = x - left
    arr[:, max(0, rx - 4): rx + 5] = 255
    return Image.fromarray(arr)

def segment_lines_wide(img: Image.Image, fid: str = None, overflow: int = OVERFLOW,
                       min_dist=38, prominence=10, min_h=30, pad=6):
    narrow = crop_text_column(img, fid)
    wide = crop_text_column_wide(img, fid, overflow)
    a = np.array(narrow.convert("L"))
    h = a.shape[0]
    rs = uniform_filter1d((a < 150).astype(float).sum(axis=1), 9)
    valleys, _ = find_peaks(rs.max() - rs, distance=min_dist, prominence=prominence)
    b = [0] + list(valleys) + [h]
    out = []
    for i in range(len(b) - 1):
        y0, y1 = b[i], b[i + 1]
        if y1 - y0 < min_h:
            continue
        out.append(wide.crop((0, max(0, y0 - pad), wide.width, min(h, y1 + pad))))
    return out or [wide]

LABELS = {
 "crop04": {0:"серые средне-мелковкрапленные", 1:"порфировые. Вкрапленники представ", 2:"лены плагиоклазом, темноцветны", 3:"ми минералами, которые заме", 4:"щены хлоритом. Порода трещи"},
 "crop05a": {1:"Андезибазальты зеленовато-серые", 2:"средне-мелковкрапленные, мин", 3:"далекаменные. Миндалины", 4:"10-15% размером от 3-5 до 15-20мм,", 5:"выполнены преимущественно", 6:"хлоритом. Порода хлоритизи"},
 # picture crop05c carries the text that ground_truth.json lists under crop05b
 "crop05c": {0:"Андезибазальты серовато-бурые", 1:"средне-мелковкрапленные,", 2:"порфировые. Порода интенсивно", 3:"трещиновата, по трещинам", 4:"гематитизирована, в интервале", 5:"271.7-271.9 по трещинам местами", 6:"кварц. Порода пропитана"},
 "crop06": {1:"Метасоматиты зеленовато", 2:"бурые интенсивно хлорити", 3:"зированы с кварц-хлоритовы", 4:"ми включениями размером"},
 "crop07": {0:"зеленое, средне-мелковкрапленные", 2:"(до 10-15%) вополнена хлори", 3:"том, редко кварцем. Порода", 4:"хлоритизирована, гемати"},
 "crop08": {1:"Андезибазальты брекчированное серо", 2:"вато-бурое, средне-мелковкрапленные", 3:"Порода интенсивно пропитана", 4:"гидроокислами железа. В породе", 5:"отмечается множество кварц"},
 "crop09": {1:"средне-мелковкрапленные, порфировые.", 2:"Вкрапленники представлены плагиок", 3:"лазом и темноцветными минералами", 4:"Порода гематитизирована, слабо", 5:"хлоритизирована. Наблюдаются", 6:"кварц-кальцитовые прожилки мощностью"},
 "crop10": {2:"Миндалины выполнена хлоритом,", 3:"количество до 3-5%, размером до 3-6мм"},
 "crop11": {0:"Брекчии (конгломерат-брекчии)", 1:"зеленовато-бурого цвета,", 2:"интенсивно окварцованные, хло", 3:"ритизированные. Обломки от", 4:"угловатой до окатанной", 5:"формы размером от 6мм до", 6:"3-4см. Обломки представлены", 7:"вулканитами андезибазальто"},
 "crop12": {0:"Брекчии зеленовато-бурого цвета.", 2:"формы размером от 3-5мм до 3-5см.", 3:"Обломки представлены вулка", 5:"Андезибазальты средне-мелковкрап", 6:"ленные, порфировые. Порода"},
 "crop13": {0:"ватым оттенком, средне-мелковкрап", 1:"ленные, порфировые. В породе наблю", 2:"дается множество включений (до 20-30%)", 3:"гидроокислов железа размером до 3-4мм,", 4:"а также в виде полос. Порода"},
 "crop14": {0:"Туфопесчаники коричневато-крас", 1:"ные, мелкозернистые. Порода", 2:"состоит из мелких обломков"},
 "crop15": {0:"мелкозернистое, пироксен-плагиоклазо", 1:"вые. Порода хлоритизирована и", 2:"гематитизирована. Гематитизация", 4:"размером 1-3мм. В породе наблюдаются"},
 "crop17": {2:"далекаменные. Миндалины"},
 "crop18": {1:"Андезибазальты брекчированные", 2:"зеленовато-бурые, средне-мелко", 3:"вкрапленные. Обломки размером", 4:"до 10мм, угловатой формы,", 5:"представлены вулканическим"},
 "crop19": {0:"более 5-10% от массы породы размером", 1:"3-5мм. Порода хлоритизирована,", 2:"трещиновата, по трещинам корочки", 3:"кальцита. Наблюдаются кальцит-", 4:"хлоритовые прожилки мощностью", 5:"до 5мм, ориентированные под", 6:"углами преимущественно 70-80°"},
 "crop20": {3:"хлоритом, редко плагиоклазом,", 4:"размером 5мм, редко 10мм в количестве", 5:"15-20% от массы породы. Порода"},
 "crop21": {0:"мелковкрапленные, миндалекаменные.", 1:"Миндалины до 10% выполнены", 2:"хлоритом размером до 7мм.", 3:"Порода хлоритизирована, участками", 4:"пропитана гидроокислами железа", 5:"с редкими кальцитовыми прожилками", 6:"мощностью до 3мм. Контакт посте", 7:"пенный"},
 "crop22": {0:"Андезибазальты серо-бурые, брекчи", 1:"рованные, средне-мелковкрапленные", 2:"порфировые. Порода гематитизирована", 4:"кварц-кальцитовых включений"},
 "crop25": {0:"той основной массой. Порода", 1:"хлоритизирована, участками про", 2:"питана в виде полос гидроокис", 3:"лами железа. Порода трещиноватая, по", 4:"трещинам хлоритизирована, карбо"},
 "crop27": {1:"Трахибазальты красно-бурые средне", 2:"мелковкрапленные. Порода окварцована,", 3:"слабо хлоритизирована. Отмечаются"},
 "crop28": {5:"Долериты буровато-серые с мелко", 6:"зернистой основной массой. В", 7:"породе отмечается множество вклю", 8:"чений размером до 3мм гидроокис", 9:"лов железа. Порода хлоритизирова"},
}

EXCLUDED_FRAGMENTS = {
 "crop05b": "picture shows text for which no transcription exists (transcription of crop05b matches picture crop05c)",
 "crop16": "transcription does not match the picture",
 "crop23": "transcription does not match the picture",
 "crop24": "transcription does not match the picture",
 "crop26": "transcription does not match the picture (picture shows the end of the previous entry)",
}

# =====================  MAIN: line-level fine-tuning with fragment-level 4-fold CV  =====================
import subprocess, sys, json, random, pathlib, time, zlib, statistics as st
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers", "pymorphy3", "pymorphy3-dicts-ru"])
import torch
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from google.colab import drive, files
drive.mount('/content/drive')
PROJECT_DIR = pathlib.Path('/content/drive/MyDrive/GeoHTR')
DATASET_DIR = PROJECT_DIR / 'dataset'
assert DATASET_DIR.exists(), "Нет папки GeoHTR/dataset на Drive"
sys.path.insert(0, str(PROJECT_DIR))
assert torch.cuda.is_available(), "Включи GPU: Runtime -> Change runtime type -> T4 GPU"
device = "cuda"

MODEL_NAME = "kazars24/trocr-base-handwritten-ru"
processor = TrOCRProcessor.from_pretrained(MODEL_NAME)
tok = processor.tokenizer

def load_model():
    m = VisionEncoderDecoderModel.from_pretrained(MODEL_NAME).to(device)
    for cfg in (m.config, m.generation_config):          # BOTH are needed
        cfg.decoder_start_token_id = tok.cls_token_id
        cfg.pad_token_id = tok.pad_token_id
    return m

# ---------- metrics (micro-averaged: total edits / total reference length) ----------
def lev(a, b):
    if len(a) < len(b): a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + (ca != cb)))
        prev = cur
    return prev[-1]
def micro_cer(pairs): return sum(lev(r, h) for r, h in pairs) / max(1, sum(len(r) for r, h in pairs))
def micro_wer(pairs): return sum(lev(r.split(), h.split()) for r, h in pairs) / max(1, sum(len(r.split()) for r, h in pairs))

# ---------- data: line images cut from the 27 fragments, labels from line_labels ----------
samples = []   # dict(fid, idx, img, text)
for fid in sorted(LABELS):
    img = Image.open(DATASET_DIR / 'images' / f'{fid}.jpg')
    lines = segment_lines_wide(img, fid)
    for idx, text in LABELS[fid].items():
        samples.append(dict(fid=fid, idx=idx, img=lines[idx].convert('RGB'), text=text))
fids = sorted(LABELS)
random.Random(42).shuffle(fids)
K = 4
folds = [fids[i::K] for i in range(K)]
print(f"{len(samples)} размеченных строк из {len(fids)} фрагментов; фолды (по фрагментам, без пересечений):")
for i, f in enumerate(folds): print(" fold", i, sorted(f), sum(1 for s in samples if s['fid'] in f), "строк")

@torch.no_grad()
def recognize(model, imgs, bs=16, beams=4):
    model.eval(); out = []
    for i in range(0, len(imgs), bs):
        pv = processor(images=imgs[i:i+bs], return_tensors='pt').pixel_values.to(device)
        ids = model.generate(pv, max_length=64, num_beams=beams)
        out += [t.strip() for t in processor.batch_decode(ids, skip_special_tokens=True)]
    return out

# ---------- synthetic handwriting-font lines (clearly synthetic) ----------
synth = []
try:
    from synthetic_augmentation import augment_real_image, render_synthetic_line
    from geo_dictionary import ROCK_TYPES, TEXTURE_STRUCTURE, ALTERATION, MINERALS, STRUCTURAL
    vocab = {"rock": ROCK_TYPES, "texture": TEXTURE_STRUCTURE, "alteration": ALTERATION, "mineral": MINERALS, "structural": STRUCTURAL}
    fonts = [PROJECT_DIR / 'fonts' / 'MarckScript.ttf', PROJECT_DIR / 'fonts' / 'Neucha.ttf']
    assert all(f.exists() for f in fonts), "нет шрифтов в GeoHTR/fonts"
    rng = random.Random(0)
    for i in range(150):
        t, im = render_synthetic_line(vocab, rng=rng, font_path=str(fonts[i % 2]), font_size=[32, 36, 40, 44][i % 4])
        synth.append((im.convert('RGB'), t))   # (image, text) like the real items
    print("синтетических строк:", len(synth))
except Exception as e:
    print("!! синтетика недоступна, вариант real+synth будет пропущен:", repr(e))
    def augment_real_image(img, seed=None): return img

def train(model, real, extra, epochs, lr=2e-5, bs=4, seed=0):
    torch.manual_seed(seed); rnd = random.Random(seed)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    for ep in range(epochs):
        model.train()
        items = [(augment_real_image(s['img'], seed=zlib.crc32(f"{s['fid']}-{s['idx']}-{ep}".encode()) % 10_000), s['text']) for s in real]
        items += extra
        rnd.shuffle(items); tot = 0
        for i in range(0, len(items), bs):
            b = items[i:i+bs]
            pv = processor(images=[x[0] for x in b], return_tensors='pt').pixel_values.to(device)
            lab = tok([x[1] for x in b], padding='max_length', max_length=64, truncation=True, return_tensors='pt').input_ids
            lab[lab == tok.pad_token_id] = -100
            loss = model(pixel_values=pv, labels=lab.to(device)).loss
            loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); opt.zero_grad(); tot += loss.item() * len(b)
        if ep in (0, epochs // 2, epochs - 1): print(f"    epoch {ep+1}/{epochs} train loss {tot/len(items):.3f}")
    return model

results = {"zero_shot": [], "real": [], "real+synth": []}
variants = [("zero_shot", None, 0), ("real", [], 15)] + ([("real+synth", synth, 8)] if synth else [])
for name, extra, epochs in variants:
    print(f"\n===== вариант: {name} =====")
    for k in range(K):
        t0 = time.time()
        test = [s for s in samples if s['fid'] in folds[k]]
        train_s = [s for s in samples if s['fid'] not in folds[k]]
        model = load_model()
        if name != "zero_shot":
            train(model, train_s, extra, epochs)
        hyps = recognize(model, [s['img'] for s in test])
        for s, h in zip(test, hyps):
            results[name].append(dict(fold=k, fid=s['fid'], idx=s['idx'], ref=s['text'], hyp=h))
        pairs = [(s['text'], h) for s, h in zip(test, hyps)]
        print(f"  fold {k}: тест {len(test)} строк, CER {micro_cer(pairs):.3f}  WER {micro_wer(pairs):.3f}  ({time.time()-t0:.0f} c)")
        del model; torch.cuda.empty_cache()

summary = {}
print("\n================ ИТОГ (все 105 строк, каждая оценена ровно один раз, на фрагментах, которых не было в обучении) ================")
for name in results:
    if not results[name]: continue
    pairs = [(r['ref'], r['hyp']) for r in results[name]]
    per_fold = [micro_cer([(r['ref'], r['hyp']) for r in results[name] if r['fold'] == k]) for k in range(K)]
    summary[name] = dict(n_lines=len(pairs), cer=micro_cer(pairs), wer=micro_wer(pairs), cer_per_fold=per_fold)
    print(f"{name:11s} CER {summary[name]['cer']:.3f}  WER {summary[name]['wer']:.3f}   по фолдам: {[round(x,3) for x in per_fold]}")

out = dict(summary=summary, results=results, folds=folds)
p = PROJECT_DIR / 'results_linefinetune.json'
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("\nсохранено:", p)
best = min((n for n in summary if n != 'zero_shot'), key=lambda n: summary[n]['cer'])
print(f"\n--- ПОСТРОЧНО, вариант {best} (REF -> HYP): скопируй всё от строки SUMMARY ---")
print("SUMMARY", json.dumps(summary, ensure_ascii=False))
for r in results[best]:
    print(f"{r['fid']}_{r['idx']:02d} | {r['ref']} | {r['hyp']}")
try: files.download(str(p))
except Exception as e: print("download не сработал:", e)
