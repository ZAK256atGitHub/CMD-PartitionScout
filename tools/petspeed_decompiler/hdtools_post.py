"""Post-processing of the listing from petspeed.py, specifically for hd-tools.64.

Call:
    python3 hdtools_post.py LISTING.txt C64RAM.bin

- Array elements with a fixed index (the compiler stores them at fixed
  addresses) are written as array accesses again; the arrays are listed in ARR.
- String variables get a $: from the type byte in the C64 memory (64 KB, e.g.
  from a VICE snapshot while HD-Tools runs) and from their use.
"""
import re, sys
from pathlib import Path
txt = Path(sys.argv[1]).read_text(encoding="utf-8")
ram = Path(sys.argv[2]).read_bytes()
ARR = [(0x2BD6, 5, 0, 30, ""), (0x2C71, 3, 0, 7, "$"), (0x2C89, 5, 1, 7, "")]
def elem(a):
    for base, size, lo, hi, suf in ARR:
        if (a - base) % size == 0 and lo <= (a - base) // size <= hi and a != base:
            return "V%04X%s(%d)" % (base, suf, (a - base) // size)
    return None
txt = re.sub(r"\bV([0-9A-F]{4})\b(?!\()", lambda mo: elem(int(mo.group(1), 16)) or mo.group(0), txt)
# String variables
strs = {n for n in set(re.findall(r"\bV([0-9A-F]{4})\b", txt))
        if 0x2800 <= int(n, 16) < 0x2B00 and ram[int(n, 16) + 6] == 0xFF}
STRX = re.compile(r'^\s*\S+\s+V([0-9A-F]{4}) = ("|CHR\$|STR\$|LEFT\$|RIGHT\$|MID\$)')
for line in txt.splitlines():
    mo = STRX.match(line)
    if mo: strs.add(mo.group(1))
    mo = re.match(r'^\s*\S+\s+GET(?:#\S+,| )V([0-9A-F]{4})$', line)
    if mo: strs.add(mo.group(1))
for n in re.findall(r'\bV([0-9A-F]{4}) (?:=|<>) "', txt): strs.add(n)
strs.update(["2C71"])
txt = re.sub(r"\bV(%s)\b(?![$(0-9A-F])" % "|".join(sorted(strs)), r"V\1$", txt)
txt = txt.replace("V2C71(", "V2C71$(")
txt = txt.replace("V2C71$ = ", "V2C71$(0) = ")
txt = re.sub(r"V2C71\$(?!\()", "V2C71$(0)", txt)
sys.stdout.write(txt)
