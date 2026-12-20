"""Decompiler for the intermediate code of the BASIC compiler Petspeed (C64).

Developed on hd-tools.64 (HD-Tools V1.12 by CMD), see README.md.

Call:
    python3 petspeed.py PROGRAM.prg [START END [FROM TO]]

PROGRAM is the PRG file (with load address) or a 64 KB memory image.
START/END (hex) limit the intermediate code; without them it starts at the
address from the runtime header ($0822/$0823, plus 1) and ends at the end
of the program. With FROM TO (hex) a trace of the raw commands in this range
is printed instead of the listing (for debugging).
"""
import sys
from pathlib import Path
raw = Path(sys.argv[1]).read_bytes()
if len(raw) == 0x10000:
    m = raw; prog_end = 0x10000
else:
    load = raw[0] | raw[1] << 8
    m = bytes(load) + raw[2:]; prog_end = len(m)
    m = m + bytes(0x10000 - len(m))
if len(sys.argv) > 3:
    START, END = int(sys.argv[2], 16), int(sys.argv[3], 16)
else:
    START, END = (m[0x0822] | m[0x0823] << 8) + 1, prog_end

PET = {0x93:"{clr}",0x13:"{home}",0x11:"{down}",0x91:"{up}",0x1d:"{rght}",0x9d:"{left}",
       0x05:"{wht}",0x9f:"{cyn}",0x9e:"{yel}",0x12:"{rvon}",0x92:"{rvof}",0x0d:"{cr}",
       0x0e:"{lower}",0x8e:"{upper}",0x08:"{disable}",0x09:"{enable}",0x1c:"{red}",
       0x1e:"{grn}",0x1f:"{blu}",0x9a:"{lblu}",0x99:"{lgrn}",0x90:"{blk}",0x14:"{del}",0x22:"{quote}"}
def pet(b):
    out = ""
    for c in b:
        if c in PET: out += PET[c]
        elif 0x20 <= c <= 0x5f: out += chr(c)
        elif 0xc1 <= c <= 0xda: out += chr(c - 0x80).lower()
        else: out += "{$%02x}" % c
    return '"' + out + '"'

def w(a): return m[a] | m[a + 1] << 8
def flt(b):
    exp = b[0]
    if exp == 0: return "0"
    mant = ((b[1] | 0x80) << 24 | b[2] << 16 | b[3] << 8 | b[4]) / 2**32
    v = mant * 2 ** (exp - 128)
    if b[5] & 0x80: v = -v
    return ("%d" % v) if v == int(v) else repr(round(v, 9))

def var8(k): return "V%04X" % (0x2800 + 8 * k)
def var7(n): return "V%04X" % (0x2900 + 7 * n)
def absv(a): return "V%04X" % a

BIN = {0x82:"{b} + {a}",0x81:"{b} - {a}",0x88:"{a} - {b}",0x83:"{b} * {a}",0x84:"{b} / {a}",
       0x89:"{a} / {b}",0x85:"{b} ^ {a}",0x86:"{a} ^ {b}",0x8D:"{b} AND {a}",0x8F:"{b} OR {a}",
       0x94:"{b} = {a}",0x93:"{b} <> {a}",0x8B:"{b} > {a}",0x8C:"{b} < {a}",0x95:"{b} >= {a}",
       0x96:"{b} <= {a}",0x9D:"{b} = {a}",0x9C:"{b} <> {a}",0x98:"{b} > {a}",0x99:"{b} < {a}",
       0x9A:"{b} >= {a}",0x9B:"{b} <= {a}",0x91:"{b} + {a}",0x92:"{a} + {b}",
       0xDD:"LEFT$({b},{a})",0xDE:"RIGHT$({b},{a})",0xDF:"MID$({b},{a})",
       0xE0:"MID$({b},{a})",0xAA:"MID$({b},{a},{n})"}
FUN = {0x87:"-{a}",0x90:"NOT {a}",0xB5:"INT({a})",0xB4:"SGN({a})",0xB6:"ABS({a})",
       0xBA:"SQR({a})",0xBD:"EXP({a})",0xBE:"COS({a})",0xBF:"SIN({a})",0xBC:"LOG({a})",
       0xC0:"TAN({a})",0xC1:"ATN({a})",0xBB:"RND({a})",0xC2:"PEEK({a})",0xC3:"LEN({a})",
       0xC6:"ASC({a})",0xC7:"CHR$({a})",0xC5:"VAL({a})",0xC4:"STR$({a})",0xB7:"USR({a})",
       0xB8:"FRE({a})",0xB9:"POS({a})"}
SUB80 = {0:"LOAD",1:"SAVE",2:"VERIFY",3:"VERIFY",4:"TI",5:"ST",6:"TI",7:"TI",8:"TI$",9:"TI",
         10:"ST",11:"TI",12:"TI",13:"TI$",14:"TI$=",15:"π",16:"π",17:"(RUNTIME17)",18:"(RUNTIME18)"}
SUB80_B = {9, 10, 11, 13, 16}   # Value to ARG instead of FAC

def paren(e):
    return e if e.replace("$", "").replace("%", "").isalnum() or e.startswith('"') else "(" + e + ")"

def decode():
    a = START; ops = []
    while a < END:
        op = m[a]; ln = 1; info = None
        if op < 0x20: info = ("LDB", var8(op & 0x1F))
        elif op < 0x40: info = ("LDA", var8(op & 0x1F))
        elif op >= 0x60 and op < 0x80: info = ("STA", var8(op & 0x1F))
        elif op == 0x40: info = ("LDA", str(w(a + 1))); ln = 3
        elif op == 0x49: info = ("LDB", str(w(a + 1))); ln = 3
        elif op == 0x43: info = ("LDA", flt(m[a + 1:a + 7])); ln = 7
        elif op == 0x4C: info = ("LDB", flt(m[a + 1:a + 7])); ln = 7
        elif op in (0x46, 0x4F):
            L = m[a + 1]; info = ("LDA" if op == 0x46 else "LDB", pet(m[a + 2:a + 2 + L])); ln = 2 + L
        elif op == 0x52: info = ("LDA", str(m[a + 1])); ln = 2
        elif op == 0x55: info = ("LDB", str(m[a + 1])); ln = 2
        elif op == 0x58: info = ("ERR", "UNDEF'D STATEMENT"); ln = 3
        elif op in (0x41, 0x42): info = ("STI", "[$3D]")
        elif op == 0x80:
            s = m[a + 1]; info = ("SUB80", s); ln = 2
        elif op in (0xD1, 0xD2): info = ("GOTO" if op == 0xD1 else "GOSUB", w(a + 1)); ln = 3
        elif op == 0xD4: info = ("IFNOT", a + m[a + 1] + 1); ln = 2
        elif op == 0xE2:
            L = m[a + 1]; kind = "GOTO" if m[a + 2] == 0xD1 else "GOSUB"
            tg = [w(a + 3 + 2 * i) for i in range((L - 2) // 2)]
            info = ("ON", kind, tg); ln = L + 1
        elif op in (0xF0, 0xF1, 0xF2): info = ("LDA", absv(w(a + 1))); ln = 3
        elif op in (0xED, 0xEE, 0xEF): info = ("LDB", absv(w(a + 1))); ln = 3
        elif op in (0xF3, 0xF4): info = ("STA", absv(w(a + 1))); ln = 3
        elif op == 0xFC: info = ("ARR", absv(w(a + 1))); ln = 3
        elif op == 0xFD: info = ("LDA", var7(m[a + 1])); ln = 2
        elif op == 0xFE: info = ("LDB", var7(m[a + 1])); ln = 2
        elif op == 0xFF: info = ("STA", var7(m[a + 1])); ln = 2
        elif op in (0xFB, 0xA7, 0xCD, 0xAC, 0xE1): info = ("OP2", w(a + 1)); ln = 3
        elif op == 0xFA: info = ("DEF", w(a + 1), a + m[a + 5]); ln = m[a + 5]
        elif op >= 0x80: info = ("OP",)
        else: info = ("BAD",)
        ops.append((a, op, ln, info)); a += ln
    return ops

def render(ops):
    targets = set()
    for _a, _op, _ln, info in ops:
        if info[0] in ("GOTO", "GOSUB", "IFNOT"): targets.add(info[1])
        if info[0] == "ON": targets.update(info[2])
    A = B = "?"; stack = []; out = []; arr = None; midn = "?"
    cur = []; lastval = {}; forto = ("?", ""); chan = {"out": None, "in": None}
    def emit(s):
        if s.startswith("PRINT ") and chan["out"]: s = "PRINT#%s," % chan["out"] + s[6:]
        out.append((addr, s))
    for addr, op, _ln, info in ops:
        k = info[0]
        if cur and (addr in targets or k in ("GOTO","GOSUB","IFNOT","ON","OP2","STA","STI","SUB80") or (k=="OP" and op not in (0xD0,0xCF,0x8E,0xE7,0xEA,0xEC) and op not in BIN and op not in FUN and op not in (0xF5,0xF6,0xF7,0x9E,0xAB,0x8A,0x97,0xA9,0x9F,0xA0,0xA2,0xA3,0xA5,0xA6))):
            emit("PRINT " + ";".join(cur) + ";"); cur = []
        if addr in targets: out.append((addr, None))
        if k == "LDA": A = info[1]
        elif k == "LDB": B = info[1]
        elif k == "STA":
            if A in ("READ", "READ$"):
                emit("READ %s" % info[1])
            elif A in ("GET", "GET$", "INPUT", "INPUT$"):
                cmd = A.rstrip("$") + ("#%s," % chan["in"] if chan["in"] else " ")
                emit("%s%s" % (cmd, info[1]))
            else:
                emit("%s = %s" % (info[1], A))
            lastval[info[1]] = A
        elif k == "STI": emit("%s = %s" % (arr or "[?]", A))
        elif k == "ARR": arr = info[1] + "()"
        elif k == "SUB80":
            s = info[1]; name = SUB80.get(s, "SUB%d" % s)
            if s in (4, 5, 6, 7, 8, 12, 15): A = name
            elif s in SUB80_B: B = name
            elif s == 14: emit("TI$ = %s" % A)
            elif s < 4: emit("%s %s" % (name, ",".join(stack + [A]))); stack = []
            else: emit(name)
        elif k == "GOTO": emit("GOTO L%04X" % info[1])
        elif k == "GOSUB": emit("GOSUB L%04X" % info[1])
        elif k == "IFNOT": emit("IF NOT (%s) THEN GOTO L%04X" % (A, info[1]))
        elif k == "ON": emit("ON %s %s %s" % (A, info[1], ",".join("L%04X" % t for t in info[2])))
        elif k == "ERR": emit("?UNDEF'D STATEMENT")
        elif k == "DEF": emit("DEF FN (Kopf %s, Ende L%04X)" % (absv(info[1]), info[2]))
        elif k == "OP2":
            if op == 0xCD:
                emit("FOR %s = %s TO %s%s" % (absv(info[1]), A, forto[0], forto[1]))
            else:
                emit({0xFB:"FN %s", 0xA7:"FN-Param %s", 0xAC:"NEXT %s", 0xE1:"RUN/CONT %s"}[op] % absv(info[1]))
        elif k == "BAD": emit("??? $%02X" % op)
        elif k == "OP":
            if op in BIN:
                A = BIN[op].format(a=paren(A), b=paren(B), n=midn)
            elif op in FUN:
                A = FUN[op].format(a=A)
            elif op == 0xF5: stack.append(A)
            elif op == 0xF6: A = stack.pop() if stack else "?"
            elif op == 0xF7: B = stack.pop() if stack else "?"
            elif op == 0x9E: A = "0"
            elif op == 0xAB: B = "0"
            elif op == 0x8A: A = "1"
            elif op == 0x97: B = "1"
            elif op == 0xA9: midn = A
            elif op in (0x9F, 0xA0, 0xA2, 0xA3, 0xA5, 0xA6):
                base = (arr or "ARR?()").split("(")[0]
                if op in (0x9F, 0xA2, 0xA5): A = "%s(%s)" % (base, A)
                else: arr = "%s(%s)" % (base, A)
            elif op in (0xF8, 0xF9): emit("%s = %s" % (arr or "[?]", A))
            elif op == 0xD0 or op == 0xCF: cur.append(A)
            elif op == 0x8E: cur.append(",")
            elif op == 0xE7: cur.append("SPC(%s)" % A)
            elif op == 0xEA: cur.append("TAB(%s)" % A)
            elif op == 0xEC: emit("PRINT " + ";".join(cur)); cur = []
            elif op == 0xCE: emit("POKE %s,%s" % (stack.pop() if stack else "?", A))
            elif op == 0xE8: emit("SYS %s" % A)
            elif op in (0xE4, 0xE3): emit("WAIT ...,%s" % A)
            elif op in (0xAD, 0xAE, 0xAF, 0xB0):
                emit("OPEN %s" % ",".join(stack + [A])); stack = []
            elif op in (0xB1, 0xB2): emit("CLOSE %s" % A)
            elif op == 0xE5: chan["out"] = A
            elif op == 0xE6: chan["in"] = A
            elif op == 0xE9: chan["out"] = chan["in"] = None
            elif op == 0xD6: A = "INPUT"
            elif op == 0xD7: A = "INPUT$"
            elif op == 0xD9: A = "READ"
            elif op == 0xDA: A = "READ$"
            elif op == 0xDB: A = "GET"
            elif op == 0xDC: A = "GET$"
            elif op == 0xB3: pass
            elif op == 0xEB: emit("RESTORE")
            elif op == 0xD8: emit("RETURN")
            elif op == 0xD5: emit("NEXT")
            elif op == 0xCB: forto = (A, "")
            elif op == 0xCC: forto = (stack.pop() if stack else "?", " STEP " + A)
            elif op == 0xD3: emit("END")
            elif op == 0xC8: emit("NEW")
            elif op == 0xC9: emit("CLR")
            elif op == 0xCA: emit("RUN")
            elif op == 0xA4: emit("(Ende FN)")
            else: emit("OP_%02X  A=%s B=%s" % (op, A, B))
    return out

ops = decode()
if len(sys.argv) > 4:
    lo, hi = int(sys.argv[4], 16), int(sys.argv[5], 16)
    for a, _op, ln, info in ops:
        if lo <= a <= hi: print("%04X  %s  %s" % (a, m[a:a+min(ln,8)].hex(" "), info))
    sys.exit()
bad = [(a, op) for a, op, ln, i in ops if i[0] == "BAD"]
for addr, s in render(ops):
    if s is None: print("L%04X:" % addr)
    else: print("  %04X  %s" % (addr, s))
print("Ungültige Opcodes:", len(bad), " ".join("%04X:%02X" % b for b in bad[:20]), file=sys.stderr)
