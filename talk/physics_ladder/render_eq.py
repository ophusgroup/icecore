"""Draw the fallback picture of one equation box for pptx_math.py (matplotlib mathtext, STIX fonts).

    ~/data/icecore/env/scene/bin/python render_eq.py SPEC.json OUT.png INFO.json

SPEC holds the box size (inches), font size, color, alignment, line spacing and the paragraphs:
each a list of {"m": tokens} (math) or {"t": text, ...} (Arial) segments. A token is
{"k": "r"|"i", "t": text} or {"k": "sub"|"sup"|"subsup", "parts": [tokens, ...]}.
INFO gets the widest line and the height used, in inches, so the builder can warn about overflow.
PowerPoint shows the native equation; Keynote and Quick Look show this picture.
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for f in ("Arial.ttf", "Arial Bold.ttf"):
    font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/" + f)

MT = {"α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\epsilon", "θ": r"\theta",
      "λ": r"\lambda", "μ": r"\mu", "π": r"\pi", "σ": r"\sigma", "τ": r"\tau", "φ": r"\phi", "χ": r"\chi",
      "ψ": r"\psi", "ω": r"\omega", "Δ": r"\Delta", "Ψ": r"\Psi", "Φ": r"\Phi", "Σ": r"\Sigma", "⊗": r"\otimes",
      "−": "-", "≈": r"\approx", "∝": r"\propto", "×": r"\times", "·": r"\cdot", " ": r"\ ", "%": r"\%",
      "#": r"\#", "{": r"\{", "}": r"\}", "_": r"\_", "$": r"\$", "&": r"\&", " ": r"\,",
      "ℱ": r"\mathcal{F}", "≤": r"\leq", "≥": r"\geq", "∞": r"\infty", "∑": r"\sum", ">": ">", "<": "<"}


def run(txt, italic):
    out, word = [], []

    def flush():
        if word:
            w = "".join(word)
            out.append(w if italic else r"\mathrm{" + w + "}")
            word.clear()
    for ch in txt:
        if ch.isascii() and ch.isalpha():
            word.append(ch)
        else:
            flush()
            m = MT.get(ch, ch)
            out.append("{" + m + "}" if m.startswith("\\") else m)
    flush()
    return "".join(out)


def mathtext(tokens):
    out = []
    for tk in tokens:
        k = tk["k"]
        if k in ("r", "i"):
            out.append(run(tk["t"], k == "i"))
        else:
            p = [mathtext(x) for x in tk["parts"]]
            if k == "sub":
                out.append("{" + p[0] + "}_{" + p[1] + "}")
            elif k == "sup":
                out.append("{" + p[0] + "}^{" + p[1] + "}")
            else:
                out.append("{" + p[0] + "}_{" + p[1] + "}^{" + p[2] + "}")
    return "".join(out)


def main(spec_path, png, info):
    sp = json.loads(open(spec_path).read())
    w, h, size = sp["w"], sp["h"], sp["size"]
    plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "Arial"})
    fig = plt.figure(figsize=(w, h), dpi=300)
    fig.patch.set_alpha(0)
    r = fig.canvas.get_renderer()
    x, ha = {"l": (0.0, "left"), "c": (0.5, "center"), "r": (1.0, "right")}[sp["align"]]
    y, widest, used, top = 1.0, 0.0, 0.0, 0.0
    for para in sp["paras"]:
        # one text artist per segment, laid side by side, so text and math can differ in color and weight
        arts, total = [], 0.0
        for sg in para:
            if "m" in sg:
                s, col, bold, fs = "$" + mathtext(sg["m"]) + "$", sp["color"], False, size
            else:
                s = sg["t"].replace("$", r"\$")
                col, bold, fs = sg.get("color", sp["color"]), sg.get("bold", False), sg.get("size", size)
            # baseline alignment, as PowerPoint sets runs of different size in one line
            a = fig.text(0, y - size * 0.95 / 72 / h, s, fontsize=fs, color="#" + col, ha="left", va="baseline",
                         fontweight="bold" if bold else "normal")
            bb = a.get_window_extent(r)
            arts.append((a, bb.width / 300))
            total += bb.width / 300
            used = max(used, h - bb.y0 / 300)
            top = max(top, bb.y1 / 300)
        x0 = {"left": 0.0, "center": (w - total) / 2, "right": w - total}[ha]
        for a, wi in arts:
            a.set_x(x0 / w)
            x0 += wi
        widest = max(widest, total)
        y -= size * 1.2 * sp["spacing"] / 72 / h
    fig.savefig(png, dpi=300, transparent=True)
    open(info, "w").write(json.dumps({"widest_in": widest, "height_in": used, "top_in": top}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
