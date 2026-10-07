# -*- coding: utf-8 -*-
"""
GeoHTR-RF: Geological domain dictionary + post-correction module.

Real, working post-OCR/post-HTR correction for Russian geological borehole-log
text. Snaps near-miss recognizer output onto a controlled vocabulary of rock
types, alteration terms, structural descriptors, and units commonly found in
geological field journals.

Design (v2 — fixed after an internal self-test caught the v1 bug below):
    v1 used raw edit distance against the vocabulary for every word longer
    than 4 characters. That silently "corrected" words that were already
    spelled correctly (e.g. plural "андезибазальты" -> singular
    "андезибазальт", or "вкрапленники" -> "вкрапленный") just because the
    exact inflected form wasn't itself in the vocabulary list. That is a
    real defect, not a stylistic choice: it would make Table results look
    better than the method actually performs.

    v2 fixes this with a Russian morphological analyzer (pymorphy3):
      1. Lemmatize the token. If its lemma matches a vocabulary term's own
         lemma, the token is already a valid (possibly inflected) domain
         term -> leave untouched.
      2. Else, if the token is a dictionary-known Russian word with a
         reasonable parse score, it's an ordinary word, not an HTR error
         -> leave untouched.
      3. Only if neither holds (the token doesn't look like a real,
         recognized Russian word at all) does it attempt a nearest-match
         correction against the geological vocabulary by edit distance,
         and only when that best match is unique (not tied with a second
         candidate) and within a length-scaled distance threshold.

Known limitation (documented, not hidden): single-token morphological
tagging has no sentence context, so a short truncated HTR fragment that
happens to coincide with an unrelated but valid Russian word (e.g. "трещи"
parsing as a form of the verb "трещать" instead of a truncated "трещина")
will be left uncorrected. This is reported as a limitation in the paper
rather than patched over with a larger fudge factor.
"""
import re
from dataclasses import dataclass, field

try:
    import pymorphy3
    _MORPH = pymorphy3.MorphAnalyzer()
except ImportError:  # pragma: no cover
    _MORPH = None

# ---------------------------------------------------------------------------
# Controlled vocabulary
# ---------------------------------------------------------------------------

ROCK_TYPES = [
    "андезит", "андезибазальт", "базальт", "дацит", "риолит", "туф",
    "туфобрекчия", "туфопесчаник", "туфоалевролит", "песчаник", "алевролит",
    "аргиллит", "известняк", "доломит", "гранит", "гранодиорит", "диорит",
    "сиенит", "порфирит", "диабаз", "габбро", "кварцит", "сланец",
    "брекчия", "конгломерат", "мергель", "скарн", "гнейс",
]

TEXTURE_STRUCTURE = [
    "миндалекаменный", "порфировый", "афанитовый", "массивный",
    "брекчированный", "трещиноватый", "рассланцованный", "полосчатый",
    "вкрапленный", "вкрапленник", "прожилковый", "гнездовый", "пятнистый",
    "слоистый", "мелкозернистый", "среднезернистый", "крупнозернистый",
    "кавернозный",
]

ALTERATION = [
    "хлоритизирован", "хлоритизация", "серицитизирован", "серицитизация",
    "окварцован", "окварцевание", "пиритизирован", "пиритизация",
    "карбонатизирован", "карбонатизация", "каолинизирован", "каолинизация",
    "эпидотизирован", "эпидотизация", "лимонитизирован", "лимонитизация",
    "гематитизирован", "выветрелый", "ожелезнен", "ожелезнение",
    "аргиллизирован", "аргиллизация", "пропилитизирован", "пропилитизация",
]

MINERALS = [
    "кварц", "пирит", "халькопирит", "галенит", "сфалерит", "магнетит",
    "гематит", "лимонит", "хлорит", "серицит", "эпидот", "кальцит",
    "каолинит", "биотит", "полевой шпат", "плагиоклаз", "амфибол",
    "пироксен", "гранат", "турмалин", "флюорит", "барит",
]

STRUCTURAL = [
    "разлом", "контакт", "жила", "прожилок", "зона дробления",
    "зона рассланцевания", "тектоническая зона", "трещина", "кливаж",
    "складка", "сброс", "надвиг",
]

UNITS_FIELDS = [
    "интервал", "глубина", "керн", "выход керна", "азимут", "угол падения",
    "литология", "описание", "скважина", "горизонт", "забой", "устье",
]

# Short-form past-passive-participle alteration terms (e.g. "хлоритизирован")
# inflect by gender/number in real text ("хлоритизирована", "хлоритизировано",
# "хлоритизированы"). Expand those explicitly rather than relying on the
# morphological analyzer's lemma to line up with our base form.
_PARTICIPLE_SUFFIXES = ["", "а", "о", "ы"]
ALTERATION_INFLECTED = [
    base + suf
    for base in ALTERATION if not base.endswith(("ция", "ие", "ение"))
    for suf in _PARTICIPLE_SUFFIXES
]

GEO_VOCAB = sorted(set(
    ROCK_TYPES + TEXTURE_STRUCTURE + ALTERATION + ALTERATION_INFLECTED
    + MINERALS + STRUCTURAL + UNITS_FIELDS
), key=len, reverse=True)


def _lemma(word: str):
    if _MORPH is None:
        return word.lower(), False, 0.0
    p = _MORPH.parse(word)[0]
    return p.normal_form, p.is_known, p.score


_VOCAB_LEMMAS = {}
if _MORPH is not None:
    for term in GEO_VOCAB:
        lemma, _, _ = _lemma(term)
        _VOCAB_LEMMAS.setdefault(lemma, term)
else:  # pragma: no cover
    _VOCAB_LEMMAS = {t.lower(): t for t in GEO_VOCAB}


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def _max_distance(word_len: int) -> int:
    if word_len <= 4:
        return 1
    if word_len <= 8:
        return 2
    return 3


@dataclass
class Correction:
    original: str
    corrected: str
    distance: int
    applied: bool
    reason: str = ""


@dataclass
class PostCorrectionResult:
    text: str
    corrections: list = field(default_factory=list)

    def log(self):
        return [
            f"'{c.original}' -> '{c.corrected}' (edit-dist={c.distance}, "
            f"{'applied' if c.applied else 'skipped'}: {c.reason})"
            for c in self.corrections
        ]


_WORD_RE = re.compile(r"[а-яА-ЯёЁ]+", re.UNICODE)


def correct_text(text: str, vocab=None, min_word_len: int = 4,
                  known_word_score_floor: float = 0.4) -> PostCorrectionResult:
    vocab = vocab or GEO_VOCAB
    result = PostCorrectionResult(text=text)
    out_chunks = []
    last_end = 0

    for m in _WORD_RE.finditer(text):
        word = m.group(0)
        out_chunks.append(text[last_end:m.start()])
        last_end = m.end()
        lw = word.lower()

        if len(lw) < min_word_len:
            out_chunks.append(word)
            continue

        lemma, known, score = _lemma(word)

        # 1) Already a (possibly inflected) vocabulary term -> leave it.
        if lemma in _VOCAB_LEMMAS:
            out_chunks.append(word)
            continue

        # 2) A recognized ordinary Russian word -> not an HTR error, leave it.
        if known and score >= known_word_score_floor:
            out_chunks.append(word)
            continue

        # 3) Not recognized as a real word -> try nearest-match correction.
        scored = sorted(((levenshtein(lw, v), v) for v in vocab), key=lambda t: t[0])
        best_dist, best_term = scored[0]
        second_dist = scored[1][0] if len(scored) > 1 else best_dist + 99
        threshold = _max_distance(len(lw))

        if best_dist <= threshold and best_dist < second_dist:
            corrected_word = best_term if word.islower() else best_term.capitalize()
            out_chunks.append(corrected_word)
            result.corrections.append(Correction(
                original=word, corrected=corrected_word, distance=best_dist,
                applied=True,
                reason=f"not a recognized word (known={known}, score={score:.2f}); "
                       f"unique nearest vocab match (runner-up dist={second_dist})",
            ))
        else:
            out_chunks.append(word)
            result.corrections.append(Correction(
                original=word, corrected=best_term, distance=best_dist, applied=False,
                reason="no sufficiently close unique vocabulary match",
            ))

    out_chunks.append(text[last_end:])
    result.text = "".join(out_chunks)
    return result


if __name__ == "__main__":
    import json, sys, pathlib
    gt_path = pathlib.Path(__file__).parent.parent / "dataset" / "ground_truth.json"
    if not gt_path.exists():
        print("dataset/ground_truth.json not found.", file=sys.stderr)
        sys.exit(1)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    print(f"pymorphy3 available: {_MORPH is not None}")
    print(f"Vocabulary size: {len(GEO_VOCAB)} terms\n")

    # --- Self-test 1: ground truth is already correctly spelled, so the
    # corrector should touch ~0% of it. Any change here is a false positive.
    total_words, changed_fragments = 0, 0
    for k, text in gt.items():
        res = correct_text(text)
        total_words += len(_WORD_RE.findall(text))
        if res.text != text:
            changed_fragments += 1
            print(f"[{k}] UNEXPECTED CHANGE on clean ground truth:")
            for line in res.log():
                if "applied" in line:
                    print("   ", line)
    print(f"\nSelf-test (false-positive check): {changed_fragments}/{len(gt)} "
          f"ground-truth fragments altered (want: 0).")

    # --- Self-test 2: demonstrate correction on a deliberately corrupted copy
    import random
    random.seed(0)
    sample_key = sorted(gt.keys())[0]
    original = gt[sample_key]
    words = _WORD_RE.findall(original)
    if words:
        victim = max(words, key=len)
        corrupted = original.replace(victim, victim[:-2], 1) if len(victim) > 4 else original
        print(f"\nDemo on synthetically corrupted text ([{sample_key}], "
              f"truncated '{victim}' -> '{victim[:-2]}'):")
        res = correct_text(corrupted)
        for line in res.log():
            print("   ", line)
        print("   corrected text:", res.text[:120], "...")
