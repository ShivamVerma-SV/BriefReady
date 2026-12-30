import re

from app.schemas.analysis import (
    AnalysisResult,
    ConfirmedFinding,
    EvidenceStats,
    MissingFinding,
    UnclearFinding,
)

_WHITESPACE_RE = re.compile(r"\s+")
_QUOTE_EDGE_RE = re.compile(r'^[\s"\'\u201c\u201d\u2018\u2019]+|[\s"\'\u201c\u201d\u2018\u2019]+$')


def _normalize_text(value: str) -> str:
    return _WHITESPACE_RE.sub(" ", value).strip().casefold()


def _clean_quote(value: str) -> str:
    return _QUOTE_EDGE_RE.sub("", value.strip())


def quote_matches_request(quote: str, original_request: str) -> tuple[bool, str]:
    """Verify whether `quote` appears verbatim (or whitespace-normalized) in `original_request`.

    Returns (is_match, canonical_quote_text).
    """
    cleaned = _clean_quote(quote)
    if len(cleaned) < 2:
        return False, ""

    # 1. Exact substring match (fast path, preserves exact casing/punctuation).
    if cleaned in original_request:
        return True, cleaned

    # 2. Case-insensitive & whitespace-normalized match.
    norm_quote = _normalize_text(cleaned)
    norm_request = _normalize_text(original_request)
    if norm_quote and norm_quote in norm_request:
        return True, cleaned

    return False, ""


def validate_and_enforce_evidence(
    analysis: AnalysisResult,
    original_request: str,
) -> tuple[AnalysisResult, list[str], EvidenceStats]:
    """Deterministically enforce evidence rules so unsupported guesses never stay Confirmed.

    Rules:
    - Confirmed findings MUST have a supporting source_quote that matches `original_request`.
      Unsupported Confirmed findings are downgraded to Unclear for human review (or rejected if empty).
    - Unclear findings with invalid source_quote have their quote cleared and emit a warning.
    - Missing findings always carry status == "To be confirmed".
    """
    warnings: list[str] = []
    stats = EvidenceStats()

    verified_confirmed: list[ConfirmedFinding] = []
    updated_unclear: list[UnclearFinding] = []

    for finding in analysis.confirmed:
        req_text = finding.requirement.strip()
        if not req_text:
            stats.confirmed_rejected += 1
            continue

        matched, canonical_quote = quote_matches_request(finding.source_quote, original_request)
        if matched:
            verified_confirmed.append(
                finding.model_copy(
                    update={"requirement": req_text, "source_quote": canonical_quote}
                )
            )
            stats.confirmed_verified += 1
        else:
            # Downgrade rather than silently pretending the request confirmed it.
            stats.confirmed_downgraded += 1
            warnings.append(
                f"Downgraded unverified confirmed finding to Unclear: '{req_text}' "
                "(quoted phrase was not found verbatim in the original request)."
            )
            updated_unclear.append(
                UnclearFinding(
                    requirement=req_text,
                    source_quote="",
                    why_unclear=(
                        "This item was proposed as Confirmed, but its cited evidence phrase "
                        "could not be verified in the original project request."
                    ),
                    clarification_needed=(
                        "Confirm whether this requirement was explicitly requested or should "
                        "be moved to Missing / removed."
                    ),
                )
            )

    for finding in analysis.unclear:
        req_text = finding.requirement.strip()
        if not req_text:
            continue

        raw_quote = finding.source_quote.strip()
        if not raw_quote:
            stats.unclear_unverified_quote += 1
            updated_unclear.append(
                finding.model_copy(update={"requirement": req_text, "source_quote": ""})
            )
            continue

        matched, canonical_quote = quote_matches_request(raw_quote, original_request)
        if matched:
            stats.unclear_verified += 1
            updated_unclear.append(
                finding.model_copy(
                    update={"requirement": req_text, "source_quote": canonical_quote}
                )
            )
        else:
            stats.unclear_unverified_quote += 1
            warnings.append(
                f"Cleared unverified source quote on unclear finding: '{req_text}'."
            )
            updated_unclear.append(
                finding.model_copy(update={"requirement": req_text, "source_quote": ""})
            )

    verified_missing = [
        MissingFinding(
            id=item.id,
            field=item.field.strip(),
            reason=item.reason.strip(),
            status="To be confirmed",
        )
        for item in analysis.missing
        if item.field.strip()
    ]

    validated = analysis.model_copy(
        update={
            "confirmed": verified_confirmed,
            "unclear": updated_unclear,
            "missing": verified_missing,
        }
    )
    return validated, warnings, stats
