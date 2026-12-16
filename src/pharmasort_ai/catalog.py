"""Bilingual (Arabic + English) catalog of the 44 Egyptian medicines in PharmaSort v3.0."""

from __future__ import annotations

import re
from dataclasses import dataclass


def normalize_drug_slug(folder_name: str) -> str:
    """Normalize a dataset folder name into a canonical lowercase snake_case class ID."""
    cleaned = folder_name.strip().lower()
    cleaned = re.sub(r"[\s\-]+", "_", cleaned)
    cleaned = re.sub(r"[^a-z0-9_]", "", cleaned)
    return cleaned


@dataclass(frozen=True, slots=True)
class DrugCatalogEntry:
    """Reference pharmacy metadata returned to Section 8 Dashboard upon recognition."""

    class_id: str
    english_name: str
    arabic_name: str
    active_ingredient: str
    category: str


DRUG_CATALOG: dict[str, DrugCatalogEntry] = {
    # --- 23 drugs from d:\medicine (Valid set) ---
    "adwiflam": DrugCatalogEntry("adwiflam", "Adwiflam", "أدويفلام", "Diclofenac Potassium", "Analgesic / Anti-inflammatory"),
    "anallerge": DrugCatalogEntry("anallerge", "Anallerge", "أناليرج", "Chlorpheniramine Maleate", "Antihistamine"),
    "bi_alcofan": DrugCatalogEntry("bi_alcofan", "Bi-Alcofan", "باي الكوفان", "Ketoprofen", "NSAID / Analgesic"),
    "bi_profenid": DrugCatalogEntry("bi_profenid", "Bi-Profenid", "باي بروفينيد", "Ketoprofen 150mg", "NSAID / Analgesic"),
    "brufen": DrugCatalogEntry("brufen", "Brufen", "بروفين", "Ibuprofen", "NSAID / Analgesic"),
    "cardura": DrugCatalogEntry("cardura", "Cardura", "كارديورا", "Doxazosin", "Antihypertensive / BPH"),
    "cetal": DrugCatalogEntry("cetal", "Cetal", "سيتال", "Paracetamol", "Analgesic / Antipyretic"),
    "coloverin_d": DrugCatalogEntry("coloverin_d", "Coloverin-D", "كولوفيرين د", "Mebeverine + Dimethicone", "Antispasmodic / IBS"),
    "congestal": DrugCatalogEntry("congestal", "Congestal", "كونجستال", "Paracetamol + Chlorpheniramine + Pseudoephedrine", "Cold & Flu"),
    "delarex": DrugCatalogEntry("delarex", "Delarex", "ديلاريكس", "Desloratadine", "Antihistamine"),
    "farofiga": DrugCatalogEntry("farofiga", "Farofiga", "فاروفيجا", "Sildenafil", "PDE5 Inhibitor"),
    "flamotal": DrugCatalogEntry("flamotal", "Flamotal", "فلاموتال", "Diclofenac / Anti-inflammatory", "Anti-inflammatory"),
    "forbudes": DrugCatalogEntry("forbudes", "Forbudes", "فوربيودس", "Budesonide + Formoterol", "Respiratory / Asthma"),
    "limitless_magnesium": DrugCatalogEntry("limitless_magnesium", "Limitless Magnesium", "ليمتلس ماغنسيوم", "Magnesium", "Mineral Supplement"),
    "multi_relax": DrugCatalogEntry("multi_relax", "Multi-Relax", "مالتي ريلاكس", "Cyclobenzaprine", "Muscle Relaxant"),
    "neurovit": DrugCatalogEntry("neurovit", "Neurovit", "نيوروفيت", "Vitamin B1 + B6 + B12", "Neurotropic Vitamin"),
    "protofix": DrugCatalogEntry("protofix", "Protofix", "بروتوفيكس", "Pantoprazole", "Proton Pump Inhibitor"),
    "rani_f": DrugCatalogEntry("rani_f", "Rani-F", "راني فوار", "Famotidine / Antacid", "Gastric Acid Reducer"),
    "rowachol": DrugCatalogEntry("rowachol", "Rowachol", "رواتشول", "Essential Oils Terpenes", "Biliary / Gallstones"),
    "ryaltris": DrugCatalogEntry("ryaltris", "Ryaltris", "ريالتريس", "Olopatadine + Mometasone", "Allergic Rhinitis Spray"),
    "ticanase": DrugCatalogEntry("ticanase", "Ticanase", "تيكانيز", "Fluticasone Propionate", "Nasal Corticosteroid"),
    "visceralgine": DrugCatalogEntry("visceralgine", "Visceralgine", "فيسرالجين", "Tiemonium Methylsulphate", "Antispasmodic"),
    "zurcal": DrugCatalogEntry("zurcal", "Zurcal", "زوركال", "Pantoprazole 40mg", "Proton Pump Inhibitor"),
    # --- 21 drugs from d:\expiard (Expired set) ---
    "alphintern": DrugCatalogEntry("alphintern", "Alphintern", "ألفينترن", "Trypsin + Chymotrypsin", "Anti-inflammatory / Anti-edematous"),
    "ator": DrugCatalogEntry("ator", "Ator", "أتور", "Atorvastatin", "Lipid-Lowering Statin"),
    "bone_care": DrugCatalogEntry("bone_care", "Bone Care", "بون كير", "Alfacalcidol / Vitamin D3", "Bone Health"),
    "cal_preg": DrugCatalogEntry("cal_preg", "Cal-Preg", "كال بريج", "Calcium + Vitamin D3", "Calcium Supplement"),
    "chromitron": DrugCatalogEntry("chromitron", "Chromitron", "كروميترون", "Chromium + Vitamins", "Metabolic Supplement"),
    "cinacalcet": DrugCatalogEntry("cinacalcet", "Cinacalcet", "سيناكالسيت", "Cinacalcet", "Calcimimetic"),
    "coloverin_a": DrugCatalogEntry("coloverin_a", "Coloverin A", "كولوفيرين أ", "Mebeverine + Chlordiazepoxide", "Antispasmodic / IBS"),
    "dantrelax": DrugCatalogEntry("dantrelax", "Dantrelax", "دانتريلاكس", "Dantrolene Sodium", "Muscle Relaxant"),
    "dogmatil": DrugCatalogEntry("dogmatil", "Dogmatil", "دوجماتيل", "Sulpiride", "GI / Neuropsychiatric"),
    "dosin": DrugCatalogEntry("dosin", "Dosin", "دوسين", "Doxazosin", "Antihypertensive / BPH"),
    "examide": DrugCatalogEntry("examide", "Examide", "إكساميد", "Torasemide", "Loop Diuretic"),
    "ganaton": DrugCatalogEntry("ganaton", "Ganaton", "جاناتون", "Itopride", "Prokinetic / GI"),
    "hostacortin": DrugCatalogEntry("hostacortin", "Hostacortin", "هوستاكورتين", "Prednisone", "Corticosteroid"),
    "lornoxicam": DrugCatalogEntry("lornoxicam", "Lornoxicam", "لورنوكسيكام", "Lornoxicam", "NSAID / Analgesic"),
    "marcal": DrugCatalogEntry("marcal", "Marcal", "ماركال", "Calcium + Vitamin D3", "Calcium Supplement"),
    "nitroderm_tts_10": DrugCatalogEntry("nitroderm_tts_10", "Nitroderm TTS 10", "نيتروديرم", "Nitroglycerin Patch", "Antianginal"),
    "rhinopro": DrugCatalogEntry("rhinopro", "Rhinopro", "رينوبرو", "Carbinoxamine + Pseudoephedrine", "Nasal Decongestant"),
    "rositor": DrugCatalogEntry("rositor", "Rositor", "روزيتور", "Rosuvastatin", "Lipid-Lowering Statin"),
    "tavacin": DrugCatalogEntry("tavacin", "Tavacin", "تافاسين", "Levofloxacin", "Fluoroquinolone Antibiotic"),
    "thrombex": DrugCatalogEntry("thrombex", "Thrombex", "ثرومبيكس", "Clopidogrel", "Antiplatelet"),
    "unsiatem": DrugCatalogEntry("unsiatem", "Unsiatem", "أونسياتيم", "Pharmaceutical Formulation", "Prescription Medicine"),
}


def lookup_drug_entry(class_id: str) -> DrugCatalogEntry:
    """Return catalog metadata for a recognized drug class, falling back cleanly if new."""
    slug = normalize_drug_slug(class_id)
    if slug in DRUG_CATALOG:
        return DRUG_CATALOG[slug]
    pretty = class_id.replace("_", " ").title()
    return DrugCatalogEntry(
        class_id=slug,
        english_name=pretty,
        arabic_name=pretty,
        active_ingredient="Unknown",
        category="General",
    )
