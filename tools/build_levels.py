"""ArrowCrush_Level_Plan.xlsx (first sheet) -> data/level_plan.txt, which the game reads (LevelPlan.gd).
Only rows with "हाँ" in the column "Game में" go in; every other level stays as it was.
Checks each row and writes nothing if anything is wrong.   Run:  python tools/build_levels.py"""
import json, re, sys
from pathlib import Path
from openpyxl import load_workbook
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
KINDS = {"तस्वीर खोलो": "picture", "कम चाल": "moves", "घड़ी से दौड़": "clock", "सुनहरा तीर बचाओ": "golden",
         "निशाना लगाओ": "targets", "बर्फ़ तोड़ो": "ice", "रास्ता खोलो (डिब्बे)": "crates",
         "गुब्बारे फोड़ो": "balloons", "Boss": "boss"}
names = set(re.findall(r'"name": "([^"]+)"', (ROOT / "data/pictures.txt").read_text(encoding="utf-8")))
ws = load_workbook(ROOT / "ArrowCrush_Level_Plan.xlsx", data_only=True).worksheets[0]
rows = list(ws.iter_rows(values_only=True))
col = {str(h).strip(): i for i, h in enumerate(rows[0]) if h}
plan, bad, used = {}, [], {}
for r in rows[1:]:
    if str(r[col["Game में"]] or "").strip() != "हाँ":
        continue
    lv, pic = int(r[col["Level"]]), str(r[col["क्या बनेगा (तस्वीर)"]]).strip()
    kind, story = KINDS.get(str(r[col["चुनौती"]]).strip()), str(r[col["कहानी (English)"]] or "").strip()
    if not 6 <= lv <= 500: bad.append(f"Level {lv}: 1-5 सिखाने वाले levels हैं, यहाँ से नहीं बदलते")
    if pic not in names: bad.append(f"Level {lv}: '{pic}' नाम की तस्वीर गेम में नहीं है (sheet 'तस्वीरें' देखें)")
    if pic in used: bad.append(f"Level {lv}: '{pic}' level {used[pic]} पर भी है")
    if kind is None: bad.append(f"Level {lv}: चुनौती सूची से चुनें")
    if not story: bad.append(f"Level {lv}: कहानी (English) खाली है")
    used[pic] = lv
    plan[str(lv)] = {"kind": kind}  # the picture itself: tools/level_pictures
if bad:
    sys.exit("कुछ नहीं बदला। पहले ये ठीक करें:\n" + "\n".join(bad))
(ROOT / "data/level_plan.txt").write_text(json.dumps(plan, indent=1), encoding="utf-8", newline="\n")
print(f"{len(plan)} levels गेम में डाले")
