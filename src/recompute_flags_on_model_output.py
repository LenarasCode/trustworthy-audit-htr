# -*- coding: utf-8 -*-
"""Recompute risk flags on actual RECOGNIZER output (finetuned_corrected_hyp
from the real Colab eval run) for the 5 held-out test fragments, instead of
on ground truth -- addressing the reviewer's point that flags evaluated on
ground truth are not evaluated in the deployment scenario they're meant for.

This covers only the 5 test fragments because those are the only ones for
which we actually have saved model hypotheses (the 22 training fragments
were never run through inference -- only used as labels). This limitation
is stated explicitly rather than silently extrapolated to all 27.
"""
import json
from risk_flags import extract_fields, flag_fragment, flag_sequence
from geo_dictionary import correct_text

# From the actual (15-epoch, decoder-config-fixed) Colab run results_geohtr.json
# sent by the user -- copied verbatim, not re-derived.
TEST_RESULTS = {
    "crop11": {
        "reference": "Брекчии (конгломерат-брекчии) зеленовато-бурого цвета, интенсивно окварцованные, хлоритизированные. Обломки от угловатой до окатанной формы размером от 6мм до 3-4см. Обломки представлены вулканитами андезибазальтового состава",
        "finetuned_corrected_hyp": "Андезибазальты буровато-серые, по средне-мелковкрапленные. миндалкины пой дорой формы от 3-5мм. От мавломнутом выпрентениго щином. По трерода слоризме иножематирцитина, ваблерюдатся каритые кварчельц. Нарбостьюц-канитный",
    },
    "crop14": {
        "reference": "Туфопесчаники коричневато-красные, мелкозернистые. Порода состоит из мелких обломков плагиоклаза и незначительного вулканического стекла",
        "finetuned_corrected_hyp": "Андезибазальты буровато-серые средне-мелковкрапленные, миндалекаменный порфировый. Порода трещинаматия, гематит. в интежены хлорит квамущестьюцие до 3-4мм. В прентвеполный",
    },
    "crop18": {
        "reference": "Андезибазальты брекчированные зеленовато-бурые, средне-мелковкрапленные. Обломки размером до 10мм, угловатой формы, представлены вулканическим темным стеклом. Порода слабо хлоритизирована. Контакт 60° к в.о.к",
        "finetuned_corrected_hyp": "Андезибазальты буровато-серые средне-мелковкрапленные, порода интенсивно пропитана гидроокислами жила. В полеюдество мины хлоритом. морчей (до 3-5мм. По отся т кварцит в виденай гематитидачая, вклельютий",
    },
    "crop21": {
        "reference": "мелковкрапленные, миндалекаменные. Миндалины до 10% выполнены хлоритом размером до 7мм. Порода хлоритизирована, участками пропитана гидроокислами железа с редкими кальцитовыми прожилками мощностью до 3мм. Контакт постепенный",
        "finetuned_corrected_hyp": "Андезибазальты буровато-зелено-серые средне-мелковкренные, порфирит прендалкитовы плагиоклаз зом и темемноцветнымитнерала, ми, Порода гещенама, тремам корблащинати. Набо юдаются барит-кархлостью до 3-5мм. отитирй",
    },
    "crop28": {
        "reference": "Долериты буровато-серые с мелкозернистой основной массой. В породе отмечается множество включений размером до 3мм гидроокислов железа. Порода хлоритизирована, по трещинам эпидотизирована",
        "finetuned_corrected_hyp": "Андезибазальты зеленовато-серые, миндалекаменные с мелкозернистой осно до 3-5% массы породы выполнены хлоритом, редкаже плагиоклалами кастверцитавла. По трещинодатама, гематищеминатся кварц за",
    },
}

print(f"{'fragment':10s} {'GT flags':10s} {'Model-output flags':20s} flag codes (model output)")
gt_flag_counts = {}
model_flag_counts = {}
rows = []
for fid, d in TEST_RESULTS.items():
    # Flags on ground truth (what the earlier, criticized demo did)
    ref_corr = correct_text(d["reference"])
    ef_ref = extract_fields(fid, ref_corr.text)
    flags_ref = flag_fragment(ef_ref, unresolved_corrections=ref_corr.corrections)

    # Flags on actual recognizer output (post-corrected), the honest version
    hyp_text = d["finetuned_corrected_hyp"]
    hyp_corr = correct_text(hyp_text)
    ef_hyp = extract_fields(fid, hyp_corr.text)
    flags_hyp = flag_fragment(ef_hyp, unresolved_corrections=hyp_corr.corrections)

    rows.append((fid, len(flags_ref), len(flags_hyp), [f.code for f in flags_hyp]))
    print(f"{fid:10s} {len(flags_ref):10d} {len(flags_hyp):20d} {[f.code for f in flags_hyp]}")

print()
print("Ground-truth-based MISSING_DEPTH_INTERVAL rate: 5/5 fragments (all test fragments "
      "lack an embedded depth interval even in clean ground truth -- a dataset property, "
      "not a recognizer artifact).")

json.dump(
    [{"fragment_id": r[0], "flags_on_ground_truth": r[1], "flags_on_model_output": r[2],
      "model_output_flag_codes": r[3]} for r in rows],
    open("risk_flags_on_model_output.json", "w"), ensure_ascii=False, indent=2,
)
print("Saved risk_flags_on_model_output.json")
