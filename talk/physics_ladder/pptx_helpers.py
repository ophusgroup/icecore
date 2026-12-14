"""Native PowerPoint shape and text helpers (python-pptx), as in Colin's other deck builders."""
from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

BLACK, GRAY, ICE, ICE_LINE = "000000", "595959", "D6E6F5", "2E2D29"
MATH = "Cambria Math"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def E(v):
    return Emu(int(round(v * 914400)))


def _clear_fill(spPr):
    for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:pattFill", "a:blipFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)


def _insert_fill(spPr, el):
    ln = spPr.find(qn("a:ln"))
    if ln is not None:
        ln.addprevious(el)
    else:
        spPr.append(el)


def fill_solid(sh, color, alpha=1.0):
    spPr = sh._element.spPr
    _clear_fill(spPr)
    _insert_fill(spPr, parse_xml(f'<a:solidFill xmlns:a="{A}"><a:srgbClr val="{color}"><a:alpha val="{int(alpha * 1e5)}"/>'
                                 f'</a:srgbClr></a:solidFill>'))


def fill_grad(sh, stops, angle=90):
    gs = "".join(f'<a:gs pos="{int(p * 1e5)}"><a:srgbClr val="{c}"><a:alpha val="{int(a * 1e5)}"/></a:srgbClr></a:gs>'
                 for p, c, a in stops)
    spPr = sh._element.spPr
    _clear_fill(spPr)
    _insert_fill(spPr, parse_xml(f'<a:gradFill xmlns:a="{A}" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
                                 f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>'))


def no_fill(sh):
    spPr = sh._element.spPr
    _clear_fill(spPr)
    _insert_fill(spPr, parse_xml(f'<a:noFill xmlns:a="{A}"/>'))


def line_style(sh, color=None, width=1.0, alpha=1.0, dash=None):
    ln = sh._element.spPr.find(qn("a:ln"))
    if ln is None:
        ln = etree.SubElement(sh._element.spPr, qn("a:ln"))
    for ch in list(ln):
        ln.remove(ch)
    ln.set("w", str(int(width * 12700)))
    if color is None:
        etree.SubElement(ln, qn("a:noFill"))
        return
    ln.append(parse_xml(f'<a:solidFill xmlns:a="{A}"><a:srgbClr val="{color}"><a:alpha val="{int(alpha * 1e5)}"/>'
                        f'</a:srgbClr></a:solidFill>'))
    if dash:
        etree.SubElement(ln, qn("a:prstDash")).set("val", dash)
    ln.set("cap", "rnd")


def _strip_style(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        sh._element.remove(st)


def rect(s, x, y, w, h, name, fill=None, line=None, lw=1.0, alpha=1.0, dash=None, kind="rect"):
    sh = s.shapes.add_shape({"rect": MSO_SHAPE.RECTANGLE, "oval": MSO_SHAPE.OVAL}[kind], E(x), E(y), E(w), E(h))
    _strip_style(sh)
    if fill:
        fill_solid(sh, fill, alpha)
    else:
        no_fill(sh)
    line_style(sh, line, lw, dash=dash)
    sh.name = name
    return sh


def poly(s, pts, name, closed=True, fill=None, line=None, lw=1.0, alpha=1.0, dash=None):
    pts = [(E(x), E(y)) for x, y in pts]
    b = s.shapes.build_freeform(pts[0][0], pts[0][1], scale=1.0)
    b.add_line_segments(pts[1:], close=closed)
    sh = b.convert_to_shape()
    _strip_style(sh)
    if fill:
        fill_solid(sh, fill, alpha)
    else:
        no_fill(sh)
    line_style(sh, line, lw, dash=dash)
    sh.name = name
    return sh


def seg(s, x0, y0, x1, y1, color, width, name, alpha=1.0, dash=None, arrows=None):
    """Straight connector; arrows: 'tailEnd' (arrow at x1, y1), 'headEnd' (at x0, y0) or 'both'."""
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x0), E(y0), E(x1), E(y1))
    _strip_style(ln)
    line_style(ln, color, width, alpha, dash)
    if arrows:
        lnx = ln._element.spPr.find(qn("a:ln"))
        for end in (["headEnd", "tailEnd"] if arrows == "both" else [arrows]):
            el = etree.SubElement(lnx, qn(f"a:{end}"))
            el.set("type", "triangle")
            el.set("w", "med")
            el.set("len", "med")
    ln.name = name
    return ln


def _runs(spec):
    if isinstance(spec, str):
        return [{"text": spec}]
    return spec.get("runs") or [{"text": spec["text"]}]


def text(s, x, y, w, h, paras, size=20, color=BLACK, bold=False, italic=False, align="l", anchor="t",
         font="Arial", name=None, line_spacing=None):
    tb = s.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, "margin_" + side, E(0))
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, (str, dict)):
        paras = [paras]
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[
            spec.get("align", align) if isinstance(spec, dict) else align]
        if line_spacing:
            p.line_spacing = line_spacing
        if isinstance(spec, dict) and spec.get("bullet"):  # Colin's square Wingdings bullet, 150% line spacing
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", "228600")
            pPr.set("indent", "-228600")
            p.line_spacing = 1.5
            bf = etree.SubElement(pPr, qn("a:buFont"))
            for k, v in (("typeface", "Wingdings"), ("panose", "05000000000000000000"), ("pitchFamily", "2"),
                         ("charset", "2")):
                bf.set(k, v)
            etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
        if isinstance(spec, dict) and spec.get("space_before"):
            p.space_before = Pt(spec["space_before"])
        for r in _runs(spec):
            run = p.add_run()
            run.text = r["text"]
            f = run.font
            f.name = r.get("font", font)
            f.size = Pt(r.get("size", spec.get("size", size) if isinstance(spec, dict) else size))
            f.bold = r.get("bold", spec.get("bold", bold) if isinstance(spec, dict) else bold)
            f.italic = r.get("italic", italic)
            f.color.rgb = RGBColor.from_string(r.get("color", spec.get("color", color) if isinstance(spec, dict) else color))
            if r.get("sub"):
                run._r.get_or_add_rPr().set("baseline", "-25000")
            if r.get("sup"):
                run._r.get_or_add_rPr().set("baseline", "30000")
    if name:
        tb.name = name
    return tb


def B(*parts, color=BLACK, size=18):
    """Bullet paragraph: parts are str or run dicts."""
    return {"runs": [{"text": p} if isinstance(p, str) else p for p in parts], "bullet": True, "color": color,
            "size": size}


def M(*parts, size=22, align="l"):
    """Equation line in Cambria Math: str upright, ("x","i") italic, ("n","sub") italic subscript,
    ("n","subr") upright subscript, ("2","sup") superscript."""
    runs = []
    for p in parts:
        r = {"text": p if isinstance(p, str) else p[0], "font": MATH, "size": size}
        if isinstance(p, tuple):
            r["italic"] = p[1] in ("i", "sub", "isup")
            if p[1] in ("sub", "subr"):
                r["sub"] = True
            if p[1] in ("sup", "isup"):
                r["sup"] = True
        runs.append(r)
    return {"runs": runs, "align": align}


def pic(s, src, fit, name, halign="c", valign="m"):
    from PIL import Image
    with Image.open(src) as im:
        ar = im.size[0] / im.size[1]
    bx, by, bw, bh = fit
    if bw / bh > ar:
        h = bh
        w = bh * ar
    else:
        w = bw
        h = bw / ar
    x = bx + {"l": 0, "c": (bw - w) / 2, "r": bw - w}[halign]
    y = by + {"t": 0, "m": (bh - h) / 2, "b": bh - h}[valign]
    p = s.shapes.add_picture(str(src), E(x), E(y), E(w), E(h))
    p.name = name
    return p, (x, y, w, h)


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t
