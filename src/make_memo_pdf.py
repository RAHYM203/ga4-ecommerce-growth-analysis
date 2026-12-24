"""Turn docs/executive_memo.md into a one-page PDF. The text is taken from that file, so both always say the same."""

import re

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate

from common import ROOT

INK, SOFT = HexColor("#08090f"), HexColor("#484d5e")
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=13.6, textColor=INK, alignment=TA_LEFT, spaceAfter=5)
HEAD = ParagraphStyle("head", parent=BODY, fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=3)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Helvetica-Bold", fontSize=17, leading=21, spaceAfter=3)
NOTE = ParagraphStyle("note", parent=BODY, fontSize=9.5, textColor=SOFT, spaceAfter=8)
ITEM = ParagraphStyle("item", parent=BODY, leftIndent=13, bulletIndent=2, spaceAfter=3)


def main():
    story = []
    for line in (ROOT / "docs" / "executive_memo.md").read_text(encoding="utf-8").splitlines():
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line.strip())
        number = re.match(r"(\d+)\. (.*)", text)
        if not text:
            continue
        if text.startswith("# "):
            story.append(Paragraph(text[2:], TITLE))
        elif text.startswith("*"):
            story.append(Paragraph(text.strip("*"), NOTE))
        elif text.startswith("- "):
            story.append(Paragraph(text[2:], ITEM, bulletText="\u2022"))
        elif number:
            story.append(Paragraph(number[2], ITEM, bulletText=number[1] + "."))
        elif re.fullmatch(r"<b>[^<]*</b>", text):
            if "Money" in text:  # the chart closes the evidence part
                story.append(Image(str(ROOT / "docs" / "charts" / "funnel.png"), width=135 * mm, height=69 * mm, hAlign="LEFT"))
            story.append(Paragraph(text, HEAD))
        else:
            story.append(Paragraph(text, BODY))
    pages = []
    out = ROOT / "docs" / "executive_memo.pdf"
    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=14 * mm,
        bottomMargin=12 * mm,
        invariant=1,
        title="Where visits end before a purchase, and what to do first",
        author="Rahym",
        lang="en",
    )
    doc.build(story, onFirstPage=lambda *_: pages.append(1), onLaterPages=lambda *_: pages.append(1))
    assert len(pages) == 1, f"The memo has {len(pages)} pages, it must have one"
    print(f"Memo saved in {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
