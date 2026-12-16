"""Explicit supported grammar; regenerate only when reviewing command vocabulary."""
from pathlib import Path

rows = [
    ("forward", "FORWARD", 1, 0),
    ("go forward", "FORWARD", 1, 0),
    ("go straight", "FORWARD", 1, 0),
    ("backward", "BACKWARD", 1, 0),
    ("backwards", "BACKWARD", 1, 0),
    ("go back", "BACKWARD", 1, 0),
    ("turn left", "TURN_LEFT", 0, 90),
    ("left", "TURN_LEFT", 0, 90),
    ("turn right", "TURN_RIGHT", 0, 90),
    ("right", "TURN_RIGHT", 0, 90),
    ("stop", "STOP", 0, 0),
]
target = Path(__file__).resolve().parents[1] / "shared/grammar.tsv"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("# phrase\tintent\tcontinuous (1=true, 0=false)\tangle_deg (0=absent)\n" +
                  "".join("\t".join(map(str, row)) + "\n" for row in sorted(rows)), encoding="ascii")
print(f"{len(rows)} supported phrases -> {target}")
