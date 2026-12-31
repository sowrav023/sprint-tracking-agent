
"""Tests for Jira comment intelligence analysis."""

from src.analysis.comment_analyzer import CommentAnalyzer


def test_detect_blocker_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": "We are blocked because API credentials are unavailable.",
        "author": {"displayName": "John"},
        "created": "2026-12-28T10:00:00.000+0000",
    }]

    findings = analyzer.analyze_comments("PROJ-1", comments)

    assert any(f["category"] == "blocker" for f in findings)
    assert findings[0]["issue_key"] == "PROJ-1"
    assert findings[0]["author"] == "John"
    assert findings[0]["status"] == "needs_review"


def test_detect_risk_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{"body": "The deployment is at risk."}]

    findings = analyzer.analyze_comments("PROJ-2", comments)

    assert any(f["category"] == "risk" for f in findings)


def test_detect_dependency_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{"body": "This task depends on another team."}]

    findings = analyzer.analyze_comments("PROJ-3", comments)

    assert any(f["category"] == "dependency" for f in findings)


def test_detect_delay_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{"body": "The deployment has been delayed."}]

    findings = analyzer.analyze_comments("PROJ-4", comments)

    assert any(f["category"] == "delay" for f in findings)


def test_detect_action_item_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{"body": "Please investigate the login failure."}]

    findings = analyzer.analyze_comments("PROJ-5", comments)

    assert any(f["category"] == "action_item" for f in findings)


def test_detect_unresolved_issue_in_comment():
    analyzer = CommentAnalyzer()

    comments = [{"body": "The issue is still unresolved."}]

    findings = analyzer.analyze_comments("PROJ-6", comments)

    assert any(f["category"] == "unresolved" for f in findings)


def test_extract_text_from_jira_adf():
    analyzer = CommentAnalyzer()

    adf_body = {
        "type": "doc",
        "version": 1,
        "content": [{
            "type": "paragraph",
            "content": [
                {"type": "text", "text": "We are blocked"},
                {"type": "text", "text": " waiting for API access"},
            ],
        }],
    }

    comments = [{"body": adf_body}]

    findings = analyzer.analyze_comments("PROJ-7", comments)

    assert any(f["category"] == "blocker" for f in findings)
    assert "We are blocked" in findings[0]["comment"]


def test_ignore_comments_without_findings():
    analyzer = CommentAnalyzer()

    comments = [
        {"body": "Development is progressing normally."},
        {"body": ""},
        {"body": None},
    ]

    findings = analyzer.analyze_comments("PROJ-8", comments)

    assert findings == []


def test_comment_can_have_multiple_categories():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": "Deployment is delayed because we are waiting for another team."
    }]

    findings = analyzer.analyze_comments("PROJ-9", comments)

    categories = {f["category"] for f in findings}

    assert "delay" in categories
    assert "dependency" in categories


def test_unknown_author_is_handled():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": "The issue is at risk.",
        "author": None,
    }]

    findings = analyzer.analyze_comments("PROJ-10", comments)

    assert findings
    assert findings[0]["author"] == "Unknown"


def test_evidence_is_preserved():
    analyzer = CommentAnalyzer()

    comments = [{"body": "We are blocked waiting for credentials."}]

    findings = analyzer.analyze_comments("PROJ-11", comments)

    blocker = next(f for f in findings if f["category"] == "blocker")

    assert blocker["comment"] == comments[0]["body"]
    assert blocker["evidence"]
    assert blocker["confidence"] == "medium"

def test_credentials_alone_should_not_be_blocker():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": "The credentials configuration has been completed successfully."
    }]

    findings = analyzer.analyze_comments("PROJ-12", comments)

    assert not any(
        f["category"] == "blocker"
        for f in findings
    )

def test_negated_conditions_should_not_create_findings():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": (
            "Deployment is not delayed. "
            "The issue is no longer blocked. "
            "There is no risk of failure."
        )
    }]

    findings = analyzer.analyze_comments("PROJ-13", comments)

    from pprint import pprint

    print("\nACTUAL FINDINGS:")
    pprint(findings, sort_dicts=False)

    active_categories = {"blocker", "delay", "risk"}

    assert not any(
        finding["category"] in active_categories
        for finding in findings
    )
def test_negated_and_active_conditions_in_same_comment():
    analyzer = CommentAnalyzer()

    comments = [{
        "body": (
            "Deployment is not delayed, "
            "but payment processing is blocked."
        )
    }]

    findings = analyzer.analyze_comments("PROJ-14", comments)

    categories = {finding["category"] for finding in findings}

    assert "blocker" in categories
    assert "delay" not in categories