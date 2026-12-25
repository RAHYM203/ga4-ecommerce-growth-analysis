"""No number in docs/findings.md or docs/data_quality.md may stand there unchecked.

Every number must be part of a figure that test_findings_doc.py or test_data_quality_doc.py compares with the saved results
in the same section, or be on the list of fixed values of that section below (dates, chosen levels, counts of this list).
This does not check whether the words around a number are right.
"""

import re

import test_data_quality_doc as audit
import test_findings_doc as findings

NUMBER = re.compile(r"\d[\d,.]*\d|\d")
# Problem and finding numbers, dates such as 16-25 November, chosen levels and thresholds, p-value limits, and one rounded figure from public posts.
FIXED = {
    "Findings": "1 2,000 4 61 95",
    "Main funnel": "12 95",
    "1. Traffic that looks automated exaggerated the payment problem": "80",
    "2. Most visits end before checkout": "1 10 2 25 5 50 61 75",
    "3. New visitors finish far less often than returning visitors": "0.001 3",
    "4. The buying rate began to fall before Christmas and partly recovered": "5",
    "5. Channel, device and country labels cannot guide budget decisions": "0 0.001 1 5",
    "6. Few new users come back, and fewer after early December": "1 4 6",
    "Other results": "0.001 100 200 24 3 30 31 4",
    "Limits": "1 5",
    "Can this data be trusted?": "10 11 12 4 9",
    "1. add_to_cart was barely recorded before 26 November": "1 16 21",
    "2. Purchases lost their revenue and IDs from 26 January": "2 26",
    "3. The usual order ID field is shortened and often missing": "1 3",
    "4. Some orders are recorded more than once": "30 4",
    "5. The session source is missing or unusable for most sessions": "5",
    "6. The first acquisition source is not stable": "6",
    "7. view_item is mostly category lists, not product pages": "12 7",
    "8. begin_checkout is not a separate step, and its event count drifts": "1 8",
    "9. add_to_cart never fires on product pages": "9",
    "10. Traffic that looks automated inflates product pages, carts and checkouts": "10 80",
    "11. Channel, country and device labels fail simple checks": "10 11 5",
    "12. Many product page visits have no recorded view": "12",
    "Purchases without ID and revenue": "0.001 26",
    "Smaller problems": "0 11",
    "Revenue fields": "2 500",
    "Comparison with public figures": "362,000",
    "Verdict": "11 12",
}


def sections(name):
    text = (findings.ROOT / "docs" / name).read_text(encoding="utf-8")
    parts = re.split(r"^#+ ", text, flags=re.M)
    return {p.split("\n")[0]: p for p in parts if p.strip()}


def leftovers():
    claims = [(t, f) for t, figures in findings.claims() for f in figures] + [(t, f) for t, *figures in audit.checks() for f in figures]
    for name in ("findings.md", "data_quality.md"):
        for title, body in sections(name).items():
            body = re.sub(r"\]\([^)]*\)", "]", body)
            body = re.sub(r"\[\d\d\]|`[^`]*`", " ", body)
            body = re.sub(r"\b\d{1,2}( to \d{1,2})? (November|December|January)( \d{4})?", " ", body)
            known = set(NUMBER.findall(" ".join(f for t, f in claims if title.startswith(t))))
            left = sorted(set(NUMBER.findall(body)) - known)
            if left:
                yield name, title, left


def test_no_unlisted_numbers():
    wrong = [(name, title, extra) for name, title, left in leftovers() if (extra := sorted(set(left) - set(FIXED.get(title, "").split())))]
    assert not wrong, f"numbers without a source: {wrong}"
    print("No unchecked number in findings.md and data_quality.md.")


if __name__ == "__main__":
    test_no_unlisted_numbers()
