from app.models import Memory
from app.services.conflict_detector import ConflictDetector


def test_detects_clear_date_conflict():
    detector = ConflictDetector()
    old_claim = detector.extract_claim(
        "The VegasPay product launch is scheduled for June 30, 2026. Marketing has prepared the campaign for that date."
    )
    new_claim = detector.extract_claim(
        "The VegasPay product launch has moved to July 3, 2026 because the payment integration failed final testing."
    )
    old = Memory(
        id="old",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="old",
        agent_name="Product Agent",
        session_id="session-old",
        status="approved",
        claim_subject=old_claim.subject,
        claim_type=old_claim.claim_type,
        claim_value=old_claim.value,
    )
    new = Memory(
        id="new",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="new",
        agent_name="Engineering Agent",
        session_id="session-new",
        status="proposed",
        claim_subject=new_claim.subject,
        claim_type=new_claim.claim_type,
        claim_value=new_claim.value,
    )
    conflicts = detector.detect(new, [old])
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "date_change"


def test_does_not_flag_complementary_information():
    detector = ConflictDetector()
    old_claim = detector.extract_claim("VegasPay launch marketing assets are ready.")
    new_claim = detector.extract_claim("VegasPay launch support runbook has been drafted.")
    old = Memory(
        id="old",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="old",
        agent_name="Product Agent",
        session_id="session-old",
        status="approved",
        claim_subject=old_claim.subject,
        claim_type=old_claim.claim_type,
        claim_value=old_claim.value,
    )
    new = Memory(
        id="new",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="new",
        agent_name="Engineering Agent",
        session_id="session-new",
        status="proposed",
        claim_subject=new_claim.subject,
        claim_type=new_claim.claim_type,
        claim_value=new_claim.value,
    )
    assert detector.detect(new, [old]) == []


def test_invalid_llm_json_uses_deterministic_fallback():
    detector = ConflictDetector()
    old = Memory(
        id="old",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="old",
        agent_name="Product Agent",
        session_id="session-old",
        status="approved",
        claim_subject="VegasPay product launch date",
        claim_type="date",
        claim_value="June 30 2026",
    )
    new = Memory(
        id="new",
        project_id="project",
        dataset_name="forkmind_vegaspay",
        content="new",
        agent_name="Engineering Agent",
        session_id="session-new",
        status="proposed",
        claim_subject="VegasPay product launch date",
        claim_type="date",
        claim_value="July 3 2026",
    )
    classification = detector.classify_json_or_fallback("{not json", old_memory=old, new_memory=new)
    assert classification.is_conflict is True
    assert classification.conflict_type == "date_change"

