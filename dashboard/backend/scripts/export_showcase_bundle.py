"""Export the active 44 real medicines & photos from SQLite into frontend/public/showcase/ for GitHub Pages."""

from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "pharmasort.db"
CAPTURES_DIR = PROJECT_ROOT / "data" / "captures"
SHOWCASE_DIR = PROJECT_ROOT / "frontend" / "public" / "showcase"
SHOWCASE_CAPTURES = SHOWCASE_DIR / "captures"


def main() -> None:
    SHOWCASE_CAPTURES.mkdir(parents=True, exist_ok=True)
    for f in SHOWCASE_CAPTURES.glob("*"):
        if f.is_file():
            f.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        medicines = []
        for m in conn.execute("SELECT * FROM medicines ORDER BY id ASC"):
            d = dict(m)
            d["aliases"] = json.loads(d.pop("aliases_json", "[]") or "[]")
            medicines.append(d)

        inspections = []
        copied = 0
        for row in conn.execute("SELECT * FROM inspections ORDER BY id ASC"):
            d = dict(row)
            d["fail_safe_triggered"] = bool(d["fail_safe_triggered"])
            d["manually_corrected"] = bool(d["manually_corrected"])
            d["dispensed"] = bool(d["dispensed"])
            d["angle_scores"] = json.loads(d.pop("angle_scores_json", "{}") or "{}")

            for field_src, field_url in [
                ("top_image_path", "top_image_url"),
                ("side_image_path", "side_image_url"),
                ("top_roi_path", "top_roi_url"),
                ("side_roi_path", "side_roi_url"),
            ]:
                fname = d.pop(field_src, None)
                if fname and (CAPTURES_DIR / fname).exists():
                    dst = SHOWCASE_CAPTURES / fname
                    if not dst.exists():
                        shutil.copy2(CAPTURES_DIR / fname, dst)
                        copied += 1
                    d[field_url] = f"./showcase/captures/{fname}"
                else:
                    d[field_url] = None
            inspections.append(d)

        recalls = [dict(r) for r in conn.execute("SELECT * FROM recalled_batches ORDER BY id DESC")]
        events = []
        for e in conn.execute("SELECT * FROM hardware_events ORDER BY id DESC LIMIT 30"):
            ed = dict(e)
            ed["payload"] = json.loads(ed.pop("payload_json", "{}") or "{}")
            events.append(ed)
        audits = []
        for a in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 40"):
            ad = dict(a)
            ad["details"] = json.loads(ad.pop("details_json", "{}") or "{}")
            audits.append(ad)
        config = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM system_config")}

        payload = {
            "medicines": medicines,
            "inspections": inspections,
            "recalls": recalls,
            "hardware_events": events,
            "audit_logs": audits,
            "config": config,
        }
        (SHOWCASE_DIR / "data.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        print(f"Exported showcase: {len(medicines)} meds, {len(inspections)} inspections, {copied} images copied.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
