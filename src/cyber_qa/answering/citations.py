"""Deterministic citation syntax and lexical checks; never a semantic judge."""

from __future__ import annotations

import re

VALIDATOR_VERSION = "citation-lexical-v2"
CITATION = re.compile(r"\[(-?\d+)\]")
BOUNDARY = re.compile(r"[。！？!?]|\.(?=\s|$)|\n+")
TRAILING_CITATIONS = re.compile(r"(?:[ \t]*\[-?\d+\])+")
# Frozen small, language-independent rule set. No learned scorer or translation.
STOP_WORDS = frozenset("""
the and for are was were has have had this that these those with from into
not but can could would should may might will shall its their they them
then than when where which what who how why does did been being also
only such some any all each other more most use used using given
根据 这个 这些 那个 那些 一个 一种 可以 可能 以及 并且 或者 因此 所以
""".split())


def split_sentences(text: str) -> list[str]:
    """Keep citations immediately after punctuation on the preceding sentence."""
    sentences, start, scan = [], 0, 0
    while match := BOUNDARY.search(text, scan):
        end = match.end()
        if trailing := TRAILING_CITATIONS.match(text, end):
            end = trailing.end()
        sentence = text[start:end].strip()
        if sentence:
            sentences.append(sentence)
        start = scan = end
    if tail := text[start:].strip():
        sentences.append(tail)
    return sentences


def lexical_tokens(text: str) -> set[str]:
    text = CITATION.sub("", text).lower()
    tokens = set(re.findall(r"cwe-\d+|[a-z0-9]{3,}", text))
    for run in re.findall(r"[\u3400-\u9fff]+", text):
        tokens.update(run[i:i + 2] for i in range(len(run) - 1))
    return tokens - STOP_WORDS


def rates_from_counts(counts: dict) -> dict:
    denominators = {
        "valid_citation_rate": ("valid_citation_count", "citation_count"),
        "uncited_claim_rate": ("uncited_sentence_count", "sentence_count"),
        "weak_support_rate": ("weak_supported_sentence_count", "cited_sentence_count"),
    }
    rates, reasons = {}, {}
    for name, (numerator, denominator) in denominators.items():
        rates[name] = counts[numerator] / counts[denominator] if counts[denominator] else None
        if not counts[denominator]:
            reasons[name] = f"zero denominator: {denominator}"
    return {**rates, "undefined_rate_reasons": reasons}


def validate_citations(answer: str, evidence: list[dict]) -> dict:
    """Evidence text alone supplies overlap; titles/IDs cannot manufacture support."""
    if [e.get("n") for e in evidence] != list(range(1, len(evidence) + 1)):
        raise ValueError("evidence must have consecutive 1-based citation numbers")
    if len({e["passage_id"] for e in evidence}) != len(evidence):
        raise ValueError("citation evidence IDs must be unique")
    by_number = {e["n"]: e for e in evidence}
    rows = []
    counts = dict.fromkeys(("sentence_count", "citation_count", "valid_citation_count",
                           "uncited_sentence_count", "cited_sentence_count",
                           "weak_supported_sentence_count"), 0)
    for index, sentence in enumerate(split_sentences(answer), start=1):
        numbers = [int(n) for n in CITATION.findall(sentence)]
        valid_numbers = [n for n in numbers if n in by_number]
        sentence_tokens = lexical_tokens(sentence)
        overlaps = {str(n): sorted(sentence_tokens & lexical_tokens(by_number[n]["text"]))
                    for n in dict.fromkeys(valid_numbers)}
        overlap = sorted({token for tokens in overlaps.values() for token in tokens})
        in_range = all(n in by_number for n in numbers)
        weak_pass = bool(numbers) and in_range and bool(overlap)
        errors = []
        if not numbers:
            errors.append("uncited_statement")
        if not in_range:
            errors.append("citation_out_of_range")
        if numbers and not weak_pass:
            errors.append("no_lexical_weak_support")
        # Non-numeric brackets must not be silently accepted as valid references.
        if re.search(r"\[[^\[\]]*\]", CITATION.sub("", sentence)):
            errors.append("malformed_citation")
        rows.append({"sentence_index": index, "sentence_text": sentence,
                     "citation_numbers": numbers,
                     "citation_ids": [by_number[n]["passage_id"] for n in valid_numbers],
                     "has_citation": bool(numbers), "citation_in_range": in_range,
                     "lexical_overlap_tokens": overlap,
                     "lexical_overlap_by_citation": overlaps,
                     "weak_support_pass": weak_pass, "validation_errors": errors})
        counts["sentence_count"] += 1
        counts["citation_count"] += len(numbers)
        counts["valid_citation_count"] += len(valid_numbers)
        counts["uncited_sentence_count"] += not numbers
        counts["cited_sentence_count"] += bool(numbers)
        counts["weak_supported_sentence_count"] += weak_pass
    all_in_range = counts["citation_count"] == counts["valid_citation_count"]
    return {"validator_version": VALIDATOR_VERSION, **counts, **rates_from_counts(counts),
            "sentences": rows, "all_citations_in_range": all_in_range,
            "valid": bool(rows) and all(not r["validation_errors"] for r in rows),
            "validation_errors": [] if rows else ["empty_answer"],
            "semantic_support": "not_assessed", "answer_modified": False}
