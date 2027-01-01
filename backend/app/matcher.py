"""DocMilaan 3-tier cross-document matching engine.

Statuses:
- "Match"
- "Likely mismatch"
- "Check manually"

Strict name rules:
- Strips common honorific titles (Mr, Mrs, Ms, Dr, Shri, Smt, Sri, Miss) ONLY at the start.
- NEVER strips "Kumari" (or "Kumar") when it is part of a name.
- A different surname is NEVER a Match.
- Handles word order, initials, and middle names transparently with clear reasons.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from rapidfuzz import fuzz

MATCH = "Match"
LIKELY_MISMATCH = "Likely mismatch"
CHECK_MANUALLY = "Check manually"

# IMPORTANT: "kumari" is intentionally NOT in this set.
LEADING_TITLES = frozenset({"mr", "mrs", "ms", "miss", "dr", "shri", "smt", "sri"})

_ADDR_REPLACEMENTS = {
    "rd": "road",
    "st": "street",
    "ave": "avenue",
    "blvd": "boulevard",
    "ln": "lane",
    "nr": "near",
    "opp": "opposite",
    "dist": "district",
    "tal": "taluk",
    "no": "number",
}


def tokenize_name(raw_name: str, strip_leading_title: bool = True) -> list[str]:
    """Normalize a name into lowercase alphabetic/initial tokens.

    Never strips 'kumari'. Only strips honorific titles at index 0.
    """
    cleaned = re.sub(r"[^A-Za-z\s.]", " ", raw_name).lower()
    # Separate dots so "R.K. Sharma" becomes ["r", "k", "sharma"]
    cleaned = cleaned.replace(".", " ")
    tokens = [t for t in cleaned.split() if t]
    if strip_leading_title and len(tokens) > 1 and tokens[0] in LEADING_TITLES:
        tokens = tokens[1:]
    return tokens


def _extract_pin(address: str) -> str | None:
    match = re.search(r"\b([1-9]\d{5})\b", address)
    return match.group(1) if match else None


def _normalize_address_tokens(address: str) -> set[str]:
    cleaned = re.sub(r"[^A-Za-z0-9\s]", " ", address.lower())
    out: set[str] = set()
    for tok in cleaned.split():
        out.add(_ADDR_REPLACEMENTS.get(tok, tok))
    return out


def _tokens_match_with_initials(short_tok: str, full_tok: str) -> bool:
    if short_tok == full_tok:
        return True
    if len(short_tok) == 1 and full_tok.startswith(short_tok):
        return True
    if len(full_tok) == 1 and short_tok.startswith(full_tok):
        return True
    return False


def _match_sequences_with_initials(seq_a: list[str], seq_b: list[str]) -> bool:
    if len(seq_a) != len(seq_b):
        return False
    return all(_tokens_match_with_initials(a, b) for a, b in zip(seq_a, seq_b))


def compare_names(name_a: str, name_b: str, field_label: str = "Name") -> dict[str, str]:
    """Compare two person names and return status + plain-language reason."""
    tokens_a = tokenize_name(name_a)
    tokens_b = tokenize_name(name_b)

    if not tokens_a or not tokens_b:
        return {
            "status": CHECK_MANUALLY,
            "reason": f"{field_label} is missing or unreadable in one document.",
        }

    # Exact normalized match (after leading honorific title stripping only)
    if tokens_a == tokens_b:
        return {
            "status": MATCH,
            "reason": f"{field_label} matches exactly.",
        }

    # Word order variation (exact same tokens, e.g., "Sharma Rajesh Kumar" vs "Rajesh Kumar Sharma")
    if sorted(tokens_a) == sorted(tokens_b):
        return {
            "status": MATCH,
            "reason": f"{field_label} contains the exact same words in a different order.",
        }

    # Explicit "Kumari" guard: never strip "kumari"; if present in only one name, flag clearly
    has_kumari_a = "kumari" in tokens_a
    has_kumari_b = "kumari" in tokens_b
    if has_kumari_a != has_kumari_b:
        # Check whether the non-kumari tokens otherwise match the surname
        rem_a = [t for t in tokens_a if t != "kumari"]
        rem_b = [t for t in tokens_b if t != "kumari"]
        if rem_a and rem_b and rem_a[-1] != rem_b[-1] and sorted(rem_a) != sorted(rem_b):
            return {
                "status": LIKELY_MISMATCH,
                "reason": (
                    f"{field_label} differs: 'Kumari' appears in one document only "
                    f"and the last names do not match ('{rem_a[-1].title()}' vs '{rem_b[-1].title()}')."
                ),
            }
        return {
            "status": CHECK_MANUALLY,
            "reason": (
                f"{field_label} includes 'Kumari' in one document only. "
                "DocMilaan never strips 'Kumari'; please check manually."
            ),
        }

    # Single-word vs multi-word (e.g., "Meena" vs "Meena Sharma")
    if len(tokens_a) == 1 or len(tokens_b) == 1:
        if tokens_a[0] == tokens_b[0]:
            return {
                "status": CHECK_MANUALLY,
                "reason": f"One document lists only a single name while the other includes a surname.",
            }
        return {
            "status": LIKELY_MISMATCH,
            "reason": f"{field_label} does not match.",
        }

    surname_a = tokens_a[-1]
    surname_b = tokens_b[-1]

    # Check if reversed order puts the surname first (e.g. "Sharma R. K." vs "Rajesh Kumar Sharma")
    if sorted(tokens_a) != sorted(tokens_b):
        reversed_a = list(reversed(tokens_a))
        reversed_b = list(reversed(tokens_b))
        if _match_sequences_with_initials(tokens_a, tokens_b) and surname_a == surname_b:
            return {
                "status": CHECK_MANUALLY,
                "reason": (
                    f"Initial(s) align with full name words and surname '{surname_a.title()}' matches. "
                    "Please confirm they refer to the same person."
                ),
            }
        if (_match_sequences_with_initials(reversed_a, tokens_b) or _match_sequences_with_initials(tokens_a, reversed_b)):
            if tokens_a[0] == tokens_b[-1] or tokens_a[-1] == tokens_b[0]:
                return {
                    "status": CHECK_MANUALLY,
                    "reason": (
                        "Initial(s) and word order appear to align across both documents. "
                        "Please confirm manually."
                    ),
                }

    # Hard surname rule: a different surname is NEVER a Match.
    if surname_a != surname_b:
        # Handle same surname as an initial (e.g. "Rajesh S" vs "Rajesh Sharma") -> Check manually
        if _tokens_match_with_initials(surname_a, surname_b) and tokens_a[0] == tokens_b[0]:
            return {
                "status": CHECK_MANUALLY,
                "reason": "Surname appears as an initial in one document; confirm manually.",
            }
        surname_ratio = fuzz.ratio(surname_a, surname_b)
        if surname_ratio >= 80 and tokens_a[0] == tokens_b[0]:
            return {
                "status": CHECK_MANUALLY,
                "reason": (
                    f"Surname spelling differs slightly ('{surname_a.title()}' vs '{surname_b.title()}'). "
                    "Check manually — different surnames are never treated as a Match."
                ),
            }
        return {
            "status": LIKELY_MISMATCH,
            "reason": (
                f"Different surname detected ('{surname_a.title()}' vs '{surname_b.title()}'). "
                "A different surname is never a Match."
            ),
        }

    # Surnames match exactly — check middle name omission / addition
    if tokens_a[0] == tokens_b[0] and len(tokens_a) != len(tokens_b):
        return {
            "status": CHECK_MANUALLY,
            "reason": (
                "First name and surname match, but a middle name is present in one document only."
            ),
        }

    # Surnames match; first names differ
    first_ratio = fuzz.ratio(tokens_a[0], tokens_b[0])
    if _tokens_match_with_initials(tokens_a[0], tokens_b[0]):
        return {
            "status": CHECK_MANUALLY,
            "reason": "First name appears as an initial in one document while the surname matches.",
        }
    if first_ratio >= 80:
        return {
            "status": CHECK_MANUALLY,
            "reason": (
                f"Minor spelling difference in first name ('{tokens_a[0].title()}' vs '{tokens_b[0].title()}'). "
                "Please check manually."
            ),
        }

    return {
        "status": LIKELY_MISMATCH,
        "reason": f"{field_label} does not match across documents.",
    }


def _parse_dob(raw_dob: str) -> tuple[str | None, str | None]:
    """Return (kind, normalized_value) where kind is 'full', 'year', or None."""
    s = raw_dob.strip()
    if re.fullmatch(r"\d{4}", s):
        return "year", s

    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            dt = datetime.strptime(s, fmt)
            return "full", dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None, None


def compare_dob(dob_a: str, dob_b: str) -> dict[str, str]:
    kind_a, norm_a = _parse_dob(dob_a)
    kind_b, norm_b = _parse_dob(dob_b)

    if not norm_a or not norm_b:
        return {
            "status": CHECK_MANUALLY,
            "reason": "Could not reliably parse date of birth format in one or both documents.",
        }

    if kind_a == "full" and kind_b == "full":
        if norm_a == norm_b:
            return {"status": MATCH, "reason": "Date of birth matches exactly."}
        return {
            "status": LIKELY_MISMATCH,
            "reason": f"Dates of birth differ ({dob_a.strip()} vs {dob_b.strip()}).",
        }

    # Year-only on one document (common on older Aadhaar cards)
    year_a = norm_a[:4]
    year_b = norm_b[:4]
    if year_a == year_b:
        return {
            "status": CHECK_MANUALLY,
            "reason": "One document shows only the birth year; the year matches, please verify full date.",
        }
    return {
        "status": LIKELY_MISMATCH,
        "reason": f"Birth years differ ({year_a} vs {year_b}).",
    }


def compare_gender(gender_a: str, gender_b: str) -> dict[str, str]:
    def _norm(val: str) -> str | None:
        v = val.strip().lower()
        if v in {"m", "male"}:
            return "male"
        if v in {"f", "female"}:
            return "female"
        if v in {"t", "o", "transgender", "other"}:
            return "transgender"
        return None

    na, nb = _norm(gender_a), _norm(gender_b)
    if not na or not nb:
        return {
            "status": CHECK_MANUALLY,
            "reason": "Gender value could not be normalized in one or both documents.",
        }
    if na == nb:
        return {"status": MATCH, "reason": "Gender matches."}
    return {
        "status": LIKELY_MISMATCH,
        "reason": f"Gender differs ({na.title()} vs {nb.title()}).",
    }


def compare_addresses(addr_a: str, addr_b: str) -> dict[str, str]:
    pin_a = _extract_pin(addr_a)
    pin_b = _extract_pin(addr_b)

    toks_a = _normalize_address_tokens(addr_a)
    toks_b = _normalize_address_tokens(addr_b)
    if not toks_a or not toks_b:
        return {
            "status": CHECK_MANUALLY,
            "reason": "Address is incomplete or unreadable in one document.",
        }

    if pin_a and pin_b and pin_a != pin_b:
        return {
            "status": LIKELY_MISMATCH,
            "reason": f"Different PIN codes detected ({pin_a} vs {pin_b}).",
        }

    overlap = len(toks_a & toks_b)
    union = len(toks_a | toks_b)
    jaccard = overlap / union if union else 0.0
    sort_ratio = fuzz.token_sort_ratio(" ".join(sorted(toks_a)), " ".join(sorted(toks_b))) / 100.0

    if jaccard >= 0.75 or sort_ratio >= 0.85:
        return {"status": MATCH, "reason": "Address details substantially match."}
    if jaccard >= 0.4 or sort_ratio >= 0.55:
        return {
            "status": CHECK_MANUALLY,
            "reason": "Addresses share some parts (e.g., same area/PIN) but differ in wording or formatting.",
        }
    return {
        "status": LIKELY_MISMATCH,
        "reason": "Addresses appear significantly different.",
    }


def compare_against_reference(
    reference_doc: dict[str, Any],
    other_docs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compare every other document directly against the mandatory Aadhaar reference document."""
    fields_to_compare = ("name", "dob", "gender", "father_name", "address")
    ref_fields = reference_doc.get("fields", {})
    results: list[dict[str, Any]] = []

    for other in other_docs:
        other_fields = other.get("fields", {})
        for field in fields_to_compare:
            val_a = ref_fields.get(field)
            val_b = other_fields.get(field)
            if not val_a or not val_b:
                continue

            if field == "name":
                verdict = compare_names(str(val_a), str(val_b), field_label="Name")
            elif field == "father_name":
                verdict = compare_names(str(val_a), str(val_b), field_label="Father's name")
            elif field == "dob":
                verdict = compare_dob(str(val_a), str(val_b))
            elif field == "gender":
                verdict = compare_gender(str(val_a), str(val_b))
            else:
                verdict = compare_addresses(str(val_a), str(val_b))

            results.append(
                {
                    "field": field,
                    "doc_a": reference_doc.get("document_type"),
                    "doc_b": other.get("document_type"),
                    "value_a": str(val_a),
                    "value_b": str(val_b),
                    "status": verdict["status"],
                    "reason": verdict["reason"],
                }
            )

    return results


def compare_documents(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compare every pair of documents across name, dob, gender, father_name, and address.

    Only compares a field when it is present on both documents in the pair.
    """
    fields_to_compare = ("name", "dob", "gender", "father_name", "address")
    results: list[dict[str, Any]] = []

    for i in range(len(documents)):
        for j in range(i + 1, len(documents)):
            doc_a = documents[i]
            doc_b = documents[j]
            fields_a = doc_a.get("fields", {})
            fields_b = doc_b.get("fields", {})

            for field in fields_to_compare:
                val_a = fields_a.get(field)
                val_b = fields_b.get(field)
                if not val_a or not val_b:
                    continue

                if field == "name":
                    verdict = compare_names(str(val_a), str(val_b), field_label="Name")
                elif field == "father_name":
                    verdict = compare_names(str(val_a), str(val_b), field_label="Father's name")
                elif field == "dob":
                    verdict = compare_dob(str(val_a), str(val_b))
                elif field == "gender":
                    verdict = compare_gender(str(val_a), str(val_b))
                else:
                    verdict = compare_addresses(str(val_a), str(val_b))

                results.append(
                    {
                        "field": field,
                        "doc_a": doc_a.get("document_type"),
                        "doc_b": doc_b.get("document_type"),
                        "value_a": str(val_a),
                        "value_b": str(val_b),
                        "status": verdict["status"],
                        "reason": verdict["reason"],
                    }
                )

    return results
