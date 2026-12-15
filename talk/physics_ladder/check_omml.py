"""Check the native equations of a deck against decks Colin wrote in PowerPoint, and the package around them.

    python3 check_omml.py DECK.pptx

1. Every parent>child element pair inside our a14:m equations must also occur in PowerPoint-written decks
   (Colin's hand-made talks below), so PowerPoint has written that structure itself.
2. Package: the zip and every XML part parse, every part has a content type, every r:embed/r:id of a slide
   resolves to a part, no two shapes on a slide share an id (an equation's Choice and Fallback share one,
   as PowerPoint writes them).
3. No Unicode math-alphanumeric codepoints (U+1D400 to U+1D7FF) and no a14:m in any slide: PowerPoint for
   Mac drops those symbols, so equations are plain Cambria Math runs (pptx_math.py).
Exit code 1 on any problem. Run it on the merged deck too: slide copying is where ids and rels break.
"""
import posixpath
import re
import sys
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET

TALKS = "/Users/cophus/Library/CloudStorage/Dropbox/Talks/"
REFS = ["20260911_EPSIC_01.pptx", "20260809_4DSTEM_v01.pptx", "20260902_IMC_ptycho_01.pptx", "20260814_IUCr_v02.pptx",
        "20261012_Duke_01.pptx", "2026_09_25_SLAC_v01.pptx"]
NS = {"mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
      "a14": "http://schemas.microsoft.com/office/drawing/2010/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}
INV = {v: k for k, v in NS.items()}
SLIDE = re.compile(r"ppt/slides/slide\d+\.xml$")


def q(tag):
    ns, _, local = tag[1:].partition("}")
    return f"{INV.get(ns, ns)}:{local}"


def eq_pairs(z):
    pairs = set()
    for n in z.namelist():
        if SLIDE.match(n) and b"a14:m" in (x := z.read(n)):
            for m in ET.fromstring(x).iter(f"{{{NS['a14']}}}m"):
                for e in m.iter():
                    pairs |= {f"{q(e.tag)}>{q(c.tag)}" for c in e}
    return pairs


def main(path):
    problems = []
    ref = set()
    for f in REFS:
        try:
            ref |= eq_pairs(zipfile.ZipFile(TALKS + f))
        except FileNotFoundError:
            pass
    z = zipfile.ZipFile(path)
    problems += [f"equation element never written by PowerPoint: {p}" for p in sorted(eq_pairs(z) - ref)]
    if z.testzip():
        problems.append("zip CRC error")
    names = set(z.namelist())
    for n in names:
        if n.endswith((".xml", ".rels")):
            try:
                ET.fromstring(z.read(n))
            except ET.ParseError as e:
                problems.append(f"{n}: {e}")
    ct = z.read("[Content_Types].xml").decode()
    exts = {e.lower() for e in re.findall(r'Extension="(\w+)"', ct)}
    over = set(re.findall(r'PartName="([^"]+)"', ct))
    problems += [f"no content type: {n}" for n in names if not n.endswith("/") and n != "[Content_Types].xml"
                 and "/" + n not in over and n.rsplit(".", 1)[-1].lower() not in exts]
    neq = 0
    for n in sorted(x for x in names if SLIDE.match(x)):
        x = z.read(n).decode()
        neq += x.count("<a14:m>")
        # PowerPoint for Mac drops Unicode math-alphanumeric codepoints (𝑖𝜎𝑉 showed as "i"): none allowed
        bad = sorted({c for c in x if 0x1D400 <= ord(c) <= 0x1D7FF})
        if bad:
            problems.append(f"{n}: math-italic codepoints U+1D400–U+1D7FF: {''.join(bad)}")
        if "<a14:m>" in x:
            problems.append(f"{n}: OMML (a14:m) equations; write plain Cambria Math runs instead")
        relp = f"ppt/slides/_rels/{posixpath.basename(n)}.rels"
        rels = {}
        if relp in names:
            for el in ET.fromstring(z.read(relp)):
                rels[el.get("Id")] = (el.get("Target"), el.get("TargetMode"))
        for rid in set(re.findall(r'r:(?:embed|link|id)="(rId\d+)"', x)):
            if rid not in rels:
                problems.append(f"{n}: {rid} has no relationship")
            elif rels[rid][1] != "External" and posixpath.normpath(posixpath.join("ppt/slides", rels[rid][0])) not in names:
                problems.append(f"{n}: {rid} points at a missing part {rels[rid][0]}")
        ids = Counter(re.findall(r'<p:cNvPr id="(\d+)"', re.sub(r"<mc:Fallback.*?</mc:Fallback>", "", x, flags=re.S)))
        problems += [f"{n}: shape id {k} used {v} times" for k, v in ids.items() if v > 1]
    print(f"{path}: {neq} inline equations, {len(ref)} element pairs seen in PowerPoint decks")
    for p in problems:
        print("  PROBLEM", p)
    print("OK" if not problems else f"{len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
