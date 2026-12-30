import pytest
from pydantic import ValidationError

from app.schemas.analysis import AnalysisResult, ConfirmedFinding, MissingFinding, UnclearFinding
from app.services.demo_service import DEMO_LABEL, SAMPLE_PROJECT_REQUEST, DemoService
from app.services.evidence_validator import quote_matches_request, validate_and_enforce_evidence


def test_exact_and_normalized_quote_matching():
    req = "Build a modern e-commerce website for my clothing business."
    matched, quote = quote_matches_request("e-commerce website", req)
    assert matched is True
    assert quote == "e-commerce website"

    matched_norm, _ = quote_matches_request('  "MODERN   e-commerce"  ', req)
    assert matched_norm is True

    matched_bad, bad_quote = quote_matches_request("mobile iOS app", req)
    assert matched_bad is False
    assert bad_quote == ""


def test_downgrades_unverified_confirmed_finding_to_unclear():
    req = "Build a modern website for my bakery."
    analysis = AnalysisResult(
        project_title="Bakery Website",
        project_overview="Website for a bakery.",
        confirmed=[
            ConfirmedFinding(
                requirement="Bakery website",
                source_quote="website for my bakery",
                explanation="Explicit.",
            ),
            ConfirmedFinding(
                requirement="Online table reservations",
                source_quote="table booking system",
                explanation="Hallucinated by model.",
            ),
        ],
        unclear=[
            UnclearFinding(
                requirement="Design style",
                source_quote="nonexistent quote",
                why_unclear="Unclear.",
                clarification_needed="Clarify.",
            )
        ],
        missing=[
            MissingFinding(
                field="Launch date",
                reason="Missing.",
                status="Something else",  # type: ignore[arg-type]
            )
        ],
    )

    validated, warnings, stats = validate_and_enforce_evidence(analysis, req)

    assert len(validated.confirmed) == 1
    assert validated.confirmed[0].requirement == "Bakery website"
    assert len(validated.unclear) == 2
    assert validated.unclear[0].requirement == "Online table reservations"
    assert validated.unclear[0].source_quote == ""
    assert validated.unclear[1].source_quote == ""
    assert validated.missing[0].status == "To be confirmed"
    assert stats.confirmed_verified == 1
    assert stats.confirmed_downgraded == 1
    assert stats.unclear_unverified_quote == 1
    assert len(warnings) == 2


def test_demo_service_is_labeled_and_has_verified_quotes():
    demo = DemoService().analyze_demo()
    assert demo.is_demo is True
    assert demo.label == DEMO_LABEL
    assert demo.original_request == SAMPLE_PROJECT_REQUEST
    assert demo.evidence_stats.confirmed_downgraded == 0
    assert demo.evidence_stats.confirmed_verified == len(demo.analysis.confirmed)
    assert all(m.status == "To be confirmed" for m in demo.analysis.missing)


def test_analysis_schema_rejects_missing_required_fields():
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate({"project_title": "Only title"})
