"""Bottom lines of slides 34 and 35 of deck v22 in plain sentences (Colin, 15 December). Usage: SRC OUT"""
import sys

from pptx import Presentation

LINES = {"Take Home Messages: Computational Cost":
         ("Worth it for one tomogram, each alone: 0.35 Å pixels, 80 Å slices, surrogate water",
          "For one tomogram, we can use 0.35 Å pixels, 80 Å slices, or surrogate water"),
         "Recommendations for the Roadmap":
         ("Accept model error under a tenth of the noise that is left",
          "Model errors should be less than 10% of the noise left after averaging")}
prs = Presentation(sys.argv[1])


def swap(p, old, new):
    p.runs[0].text = p.text.replace(old, new)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


done = 0
for k, s in enumerate(prs.slides, 1):
    old, new = LINES.get(s.shapes.title.text_frame.text if s.shapes.title else "", (None, None))
    if old is None:
        continue
    m = [p for sh in s.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs if p.text == old]
    assert len(m) == 1, (k, len(m))
    swap(m[0], old, new)
    n = [p for p in s.notes_slide.notes_text_frame.paragraphs if old in p.text]
    for p in n:
        swap(p, old, new)
    print("slide", k, "| notes lines changed:", len(n))
    done += 1
assert done == 2
left = [(k, o) for k, s in enumerate(prs.slides, 1) for o, _ in LINES.values()
        if o in s.notes_slide.notes_text_frame.text or any(o in sh.text_frame.text for sh in s.shapes if sh.has_text_frame)]
assert not left, left
prs.save(sys.argv[2])
