"""Equations as plain text runs: Cambria Math, italic where needed, sub- and superscripts by baseline.

PowerPoint for Mac drops Unicode math-italic codepoints (U+1D400 to U+1D7FF) inside OMML (a14:m), so
"1 + iσV" showed as "1 + i". Equations are therefore ordinary DrawingML runs, as in the fixed main deck
(v17): standard Unicode (σ, V, ψ, μ, Δ, λ, ⊗, ∑) in Cambria Math, i="1" for italic, a:rPr baseline
-25000 for subscripts and +30000 for superscripts. No 2D layout (fractions are written inline).

Token grammar for a math segment:
    "exp", "=", "(", ...      upright run
    I("x")                    italic run
    Sub(base, sub), Sup(base, sup), SubSup(base, sub, sup)
                              base, sub and sup are a token or a list of tokens
A paragraph is a list of segments: Eq(*tokens) for math, Tx("text") for plain Arial text.
"""
import re
from xml.sax.saxutils import escape

from pptx.oxml import parse_xml

from pptx_helpers import E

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


# ------------------------------------------------------------------ plain runs
BASE = {"sub": -25000, "sup": 30000}


def _rpr(size, italic, color, font=CAMBRIA, bold=False, baseline=0):
    bl = f' baseline="{baseline}"' if baseline else ""
    return (f'<a:rPr lang="en-US" sz="{int(round(size * 100))}" b="{int(bold)}" i="{int(italic)}"{bl} dirty="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{font}</a:rPr>')


SCRIPT = 0.78   # sub- and superscript runs at 78% of the line size, as the fixed main deck (v17)


def _space_ops(t):
    """Spaces around binary operators, which OMML used to add (plain runs do not): '1+' -> '1 + '."""
    if t in ("+", "−", "=", "≈", "⊗"):
        return f" {t} "
    t = re.sub(r"\s*([=≈⊗])\s*", r" \1 ", t)
    return re.sub(r"(?<=[^\s(\[])\s*([+−])\s*", r" \1 ", t)


def _run(txt, italic, size, color, baseline=0):
    if baseline:
        size = size * SCRIPT
    elif not italic:
        txt = _space_ops(txt)
    sp = ' xml:space="preserve"' if txt != txt.strip() else ""
    return f"<a:r>{_rpr(size, italic, color, baseline=baseline)}<a:t{sp}>{escape(txt)}</a:t></a:r>"


def _math(tokens, size, color, baseline=0):
    out = []
    for tk in tokens:
        if isinstance(tk, str):
            out.append(_run(tk, False, size, color, baseline))
        elif tk[0] == "i":
            out.append(_run(tk[1], True, size, color, baseline))
        elif tk[0] in ("sub", "sup"):
            out.append(_math(tk[1], size, color, baseline))
            out.append(_math(tk[2], size, color, baseline or BASE[tk[0]]))
        elif tk[0] == "subsup":
            out.append(_math(tk[1], size, color, baseline))
            out.append(_math(tk[2], size, color, BASE["sub"]))
            out.append(_math(tk[3], size, color, BASE["sup"]))
        else:
            raise ValueError(tk)
    return "".join(out)


def _para_xml(segs, size, color, align, spacing):
    body = []
    for sg in segs:
        if sg[0] == "m":
            # a lone operator is a symbol being defined ("⊗: convolution"), not a binary operator: no spaces
            lone = len(sg[1]) == 1 and isinstance(sg[1][0], str)
            body.append(_math(sg[1], size, color).replace(f"> {sg[1][0]} <", f">{sg[1][0]}<") if lone
                        else _math(sg[1], size, color))
        else:
            kw = sg[2]
            sp = ' xml:space="preserve"' if sg[1] != sg[1].strip() else ""
            body.append(f'<a:r>{_rpr(kw.get("size", size), kw.get("italic", False), kw.get("color", color), ARIAL, kw.get("bold", False))}'
                        f"<a:t{sp}>{escape(sg[1])}</a:t></a:r>")
    algn = {"l": "l", "c": "ctr", "r": "r"}[align]
    return (f'<a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="{int(spacing * 1e5)}"/></a:lnSpc><a:buNone/></a:pPr>'
            + "".join(body) + f'<a:endParaRPr lang="en-US" sz="{int(round(size * 100))}" dirty="0"/></a:p>')


def eq_box(s, x, y, w, h, paras, size=22, color="000000", align="l", name="Equation", spacing=1.2):
    """Add a text box of equations (paras: list of paragraphs; a paragraph is a list of Eq/Tx segments,
    or one Eq for a math-only line). Returns the p:sp element."""
    paras = [[p] if isinstance(p, tuple) else p for p in paras]
    sid = s.shapes._next_shape_id
    body = "".join(_para_xml(p, size, color, align, spacing) for p in paras)
    xml = (f'<p:sp xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}"><p:nvSpPr><p:cNvPr id="{sid}" name="{escape(name)}"/>'
           f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
           '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
           '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="t">'
           f'<a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')
    el = parse_xml(xml)
    s.shapes._spTree.append(el)
    return el
