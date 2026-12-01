"""Explicit supported grammar; regenerate only when reviewing command vocabulary."""
from pathlib import Path

rows = []
distances = {
    200: ("0.2 meters", "zero point two meters", "point two meters"),
    500: ("0.5 meters", "zero point five meters", "point five meters", "half a meter"),
    1000: ("1 meter", "one meter", "a meter"),
    2000: ("2 meters", "two meters"),
    3000: ("3 meters", "three meters"),
    5000: ("5 meters", "five meters"),
}
for direction in ("forward", "backward"):
    for verb in ("move", "go"):
        for mm, forms in distances.items():
            for form in forms:
                rows.append((f"{verb} {direction} {form}", direction.upper(), mm, 0))
for direction in ("left", "right"):
    for angle in ("90", "ninety"):
        rows.append((f"turn {direction} {angle} degrees", f"TURN_{direction.upper()}", 0, 90))
for phrase in ("stop", "stop the wheelchair"):
    rows.append((phrase, "STOP", 0, 0))
target = Path(__file__).resolve().parents[1] / "shared/grammar.tsv"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("# phrase\tintent\tdistance_mm (0=absent)\tangle_deg (0=absent)\n" +
                  "".join("\t".join(map(str, row)) + "\n" for row in sorted(rows)), encoding="ascii")
print(f"{len(rows)} supported phrases -> {target}")
