"""Native PowerPoint equations: OMML inside a14:m, with a picture fallback for other viewers.

PowerPoint stores an equation as mc:AlternateContent. The Choice is a text box whose paragraphs hold
a14:m / m:oMath (Cambria Math, real italics, subscripts and superscripts); the Fallback is the same
box filled with a picture of the equation, which Keynote and Quick Look show. This module writes
both, in the structure PowerPoint itself writes (checked against equations made in PowerPoint in
Colin's EE292M and Covalent decks).

Token grammar for a math segment:
    "exp", "=", "(", ...      upright run
    I("x")                    italic run (letters become Unicode math italic, as PowerPoint stores them)
    Sub(base, sub), Sup(base, sup), SubSup(base, sub, sup)
                              base, sub and sup are a token or a list of tokens
A paragraph is a list of segments: Eq(*tokens) for math, Tx("text") for plain Arial text.
"""
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from pptx.oxml import parse_xml

from pptx_helpers import E

# The fallback pictures are drawn with matplotlib in the scene environment (the base Python here has
# python-pptx but a broken numpy), by render_eq.py, and cached by content.
SCENE_PY = Path.home() / "data/icecore/env/scene/bin/python"
CACHE = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/physics_ladder/eq_cache"
RENDER = Path(__file__).with_name("render_eq.py")

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "a14": "http://schemas.microsoft.com/office/drawing/2010/main",
}
CAMBRIA = ('<a:latin typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/>'
           '<a:cs typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/>')
ARIAL = ('<a:latin typeface="Arial" panose="020B0604020202020204" pitchFamily="34" charset="0"/>'
         '<a:cs typeface="Arial" panose="020B0604020202020204" pitchFamily="34" charset="0"/>')
WARN = []


def I(t):
    return ("i", t)


def _l(x):
    return x if isinstance(x, list) else [x]


def Sub(b, s):
    return ("sub", _l(b), _l(s))


def Sup(b, s):
    return ("sup", _l(b), _l(s))


def SubSup(b, s, p):
    return ("subsup", _l(b), _l(s), _l(p))


def Eq(*tokens):
    return ("m", list(tokens))


def Tx(text, **kw):
    return ("t", text, kw)


# ------------------------------------------------------------------ OMML
def _math_italic(t):
    out = []
    for ch in t:
        o = ord(ch)
        if ch == "h":
            out.append("ℎ")
        elif "a" <= ch <= "z":
            out.append(chr(0x1D44E + o - 97))
        elif "A" <= ch <= "Z":
            out.append(chr(0x1D434 + o - 65))
        elif 0x3B1 <= o <= 0x3C9:
            out.append(chr(0x1D6FC + o - 0x3B1))
        elif 0x391 <= o <= 0x3A9:
            out.append(chr(0x1D6E2 + o - 0x391))
        else:
            out.append(ch)
    return "".join(out)


def _rpr(size, italic, color, font=CAMBRIA, bold=False):
    return (f'<a:rPr lang="en-US" sz="{int(round(size * 100))}" b="{int(bold)}" i="{int(italic)}" dirty="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{font}</a:rPr>')


def _mrun(txt, italic, size, color):
    sty = "" if italic else '<m:rPr><m:sty m:val="p"/></m:rPr>'
    t = _math_italic(txt) if italic else txt
    sp = ' xml:space="preserve"' if t != t.strip() else ""
    return f"<m:r>{sty}{_rpr(size, italic, color)}<m:t{sp}>{escape(t)}</m:t></m:r>"


def _omml(tokens, size, color):
    out = []
    ctrl = f"<m:ctrlPr>{_rpr(size, True, color)}</m:ctrlPr>"
    for tk in tokens:
        if isinstance(tk, str):
            out.append(_mrun(tk, False, size, color))
        elif tk[0] == "i":
            out.append(_mrun(tk[1], True, size, color))
        elif tk[0] == "sub":
            out.append(f"<m:sSub><m:sSubPr>{ctrl}</m:sSubPr><m:e>{_omml(tk[1], size, color)}</m:e>"
                       f"<m:sub>{_omml(tk[2], size, color)}</m:sub></m:sSub>")
        elif tk[0] == "sup":
            out.append(f"<m:sSup><m:sSupPr>{ctrl}</m:sSupPr><m:e>{_omml(tk[1], size, color)}</m:e>"
                       f"<m:sup>{_omml(tk[2], size, color)}</m:sup></m:sSup>")
        elif tk[0] == "subsup":
            out.append(f"<m:sSubSup><m:sSubSupPr>{ctrl}</m:sSubSupPr><m:e>{_omml(tk[1], size, color)}</m:e>"
                       f"<m:sub>{_omml(tk[2], size, color)}</m:sub><m:sup>{_omml(tk[3], size, color)}</m:sup>"
                       f"</m:sSubSup>")
        else:
            raise ValueError(tk)
    return "".join(out)


def _para_xml(segs, size, color, align, spacing):
    body = []
    for sg in segs:
        if sg[0] == "m":
            body.append(f"<a14:m><m:oMath>{_omml(sg[1], size, color)}</m:oMath></a14:m>")
        else:
            kw = sg[2]
            sp = ' xml:space="preserve"' if sg[1] != sg[1].strip() else ""
            body.append(f'<a:r>{_rpr(kw.get("size", size), kw.get("italic", False), kw.get("color", color), ARIAL, kw.get("bold", False))}'
                        f"<a:t{sp}>{escape(sg[1])}</a:t></a:r>")
    algn = {"l": "l", "c": "ctr", "r": "r"}[align]
    return (f'<a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="{int(spacing * 1e5)}"/></a:lnSpc></a:pPr>'
            + "".join(body) + f'<a:endParaRPr lang="en-US" sz="{int(round(size * 100))}" dirty="0"/></a:p>')


# ------------------------------------------------------------------ fallback picture (render_eq.py)
def _enc(tokens):
    out = []
    for tk in tokens:
        if isinstance(tk, str):
            out.append({"k": "r", "t": tk})
        elif tk[0] == "i":
            out.append({"k": "i", "t": tk[1]})
        else:
            out.append({"k": tk[0], "parts": [_enc(x) for x in tk[1:]]})
    return out


def _fallback_png(paras, w, h, size, color, align, spacing, name):
    spec = {"w": w, "h": h, "size": size, "color": color, "align": align, "spacing": spacing,
            "paras": [[{"m": _enc(sg[1])} if sg[0] == "m" else {"t": sg[1], **sg[2]} for sg in p] for p in paras]}
    blob = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    key = hashlib.sha1((blob + RENDER.read_text()).encode()).hexdigest()[:16]
    CACHE.mkdir(parents=True, exist_ok=True)
    png, info = CACHE / f"{key}.png", CACHE / f"{key}.json"
    if not png.exists():
        (CACHE / f"{key}.spec.json").write_text(blob)
        subprocess.run([str(SCENE_PY), str(RENDER), str(CACHE / f"{key}.spec.json"), str(png), str(info)], check=True)
    meta = json.loads(info.read_text())
    if meta["widest_in"] > w * 0.98:
        WARN.append(f"{name}: equation line {meta['widest_in']:.2f} in wide in a {w:.2f} in box")
    if meta["height_in"] > h * 1.02:
        WARN.append(f"{name}: equation lines need {meta['height_in']:.2f} in in a {h:.2f} in box")
    if meta.get("top_in", 0) > h:
        WARN.append(f"{name}: equation top cut off by {meta['top_in'] - h:.2f} in")
    return io.BytesIO(png.read_bytes())


def eq_box(s, x, y, w, h, paras, size=22, color="000000", align="l", name="Equation", spacing=1.2):
    """Add an equation text box (paras: list of paragraphs; a paragraph is a list of Eq/Tx segments,
    or one Eq for a math-only line). Returns the mc:AlternateContent element."""
    paras = [[p] if isinstance(p, tuple) else p for p in paras]
    sid = s.shapes._next_shape_id
    _, rid = s.part.get_or_add_image_part(_fallback_png(paras, w, h, size, color, align, spacing, name))
    xfrm = (f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>')
    body = "".join(_para_xml(p, size, color, align, spacing) for p in paras)
    ns = " ".join(f'xmlns:{k}="{v}"' for k, v in NS.items())
    xml = (f'<mc:AlternateContent {ns}><mc:Choice Requires="a14">'
           f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{escape(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr>{xfrm}<a:noFill/></p:spPr>'
           f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="t">'
           f'<a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp></mc:Choice>'
           f'<mc:Fallback><p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{escape(name)}"/><p:cNvSpPr txBox="1">'
           '<a:spLocks noRot="1" noChangeAspect="1" noMove="1" noResize="1" noEditPoints="1" noAdjustHandles="1" '
           'noChangeArrowheads="1" noChangeShapeType="1" noTextEdit="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
           f'<p:spPr>{xfrm}<a:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'
           '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US"><a:noFill/></a:rPr>'
           '<a:t> </a:t></a:r></a:p></p:txBody></p:sp></mc:Fallback></mc:AlternateContent>')
    el = parse_xml(xml)
    s.shapes._spTree.append(el)
    return el
