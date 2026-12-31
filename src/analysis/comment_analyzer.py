
"""Analyze Jira comments for sprint blockers, risks and action items."""

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class CommentAnalyzer:
    """Extract actionable sprint intelligence from Jira comments."""

    CATEGORIES = {
        "blocker": [
            r"\bblocked\b",
            r"\bblocking\b",
            r"\bwaiting for\b",
            r"\bcannot proceed\b",
            r"\bunable to proceed\b",
            r"\baccess denied\b",
            r"\bdependency unavailable\b",
        ],
        "risk": [
            r"\bat risk\b",
            r"\bpotential issue\b",
            r"\bmight fail\b",
            r"\bmay fail\b",
            r"\bnot confident\b",
            r"\bperformance issue\b",
            r"\bquality concern\b",
        ],
        "dependency": [
            r"\bdepends on\b",
            r"\bdependent on\b",
            r"\bwaiting on\b",
            r"\bthird.party\b",
            r"\banother team\b",
            r"\bexternal team\b",
        ],
        "delay": [
            r"\bdelayed?\b",
            r"\bpostponed\b",
            r"\bslipped\b",
            r"\bmissed deadline\b",
            r"\bETA pushed\b",
            r"\bdeployment postponed\b",
        ],
        "action_item": [
    # Existing patterns
            r"\baction required\b",
            r"\bplease investigate\b",
            r"\bneed to fix\b",
            r"\bmust update\b",
            r"\bfollow up\b",
            r"\bwill investigate\b",
            r"\bwill fix\b",

    # New action request patterns
            r"\bplease complete\b",
            r"\bplease update\b",
            r"\bplease resolve\b",
            r"\bplease verify\b",
            r"\bmake sure to\b",
            r"\bneed to finish\b",
            r"\bneeds to be completed\b",
            r"\bassign someone to\b",
            r"\bensure that\b",
            r"\bensure\b",
            r"\bcomplete .{1,100}\bby\b",
            r"\bfinish .{1,100}\bby\b",
            r"\bmust complete\b",
            r"\bmust finish\b",
            r"\bshould complete\b",
            r"\bshould update\b",
        ],
        "unresolved": [
            r"\bstill unresolved\b",
            r"\bnot resolved\b",
            r"\bawaiting confirmation\b",
            r"\bneed clarification\b",
            r"\bpending confirmation\b",
            r"\bopen question\b",
        ],
    }

    def analyze_comments(
        self,
        issue_key: str,
        comments: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Analyze comments and return evidence-backed findings."""

        findings = []

        for comment in comments:
            body = self._extract_text(comment.get("body", ""))
            if not body:
                continue

            normalized = body.lower()
            categories = self._classify(normalized)

            if not categories:
                continue

            author = comment.get("author") or {}
            created = comment.get("created")

            for category in categories:
                findings.append({
                    "issue_key": issue_key,
                    "category": category,
                    "comment": body,
                    "author": author.get("displayName", "Unknown"),
                    "created": created,
                    "detected_at": datetime.now(timezone.utc),
                    "evidence": self._extract_evidence(
                        body, category
                    ),
                    "confidence": "medium",
                    "status": "needs_review",
                })

        return findings

    def _is_negated(self, text: str, match_start: int) -> bool:
        """Check whether a matched phrase is negated in its local clause."""

        preceding_text = text[:match_start]

        # Restrict negation detection to the current clause.
        boundaries = list(
            re.finditer(r"[,;.!?]|\bbut\b|\bhowever\b|\byet\b", preceding_text)
        )

        if boundaries:
            preceding_text = preceding_text[boundaries[-1].end():]

        negation_pattern = (
            r"\bnot\b"
            r"|\bno longer\b"
            r"|\bno\b"
            r"|\bnever\b"
            r"|\bwithout\b"
            r"|\bisn't\b"
            r"|\baren't\b"
            r"|\bwasn't\b"
            r"|\bweren't\b"
        )

        return bool(re.search(negation_pattern, preceding_text, re.IGNORECASE))

    def _classify(self, text: str) -> List[str]:
        """Return categories whose patterns match non-negated phrases."""

        categories = []

        for category, patterns in self.CATEGORIES.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)

                if any(
                    not self._is_negated(text, match.start())
                    for match in matches
                ):
                    categories.append(category)
                    break

        return categories

    def _extract_evidence(
        self,
        text: str,
        category: str,
    ) -> List[str]:
        """Return matching phrases as supporting evidence."""

        matches = []

        for pattern in self.CATEGORIES[category]:
            for match in re.finditer(
                pattern, text, flags=re.IGNORECASE
            ):
                matches.append(match.group(0))

        return list(dict.fromkeys(matches))

    def _extract_text(self, body: Any) -> str:
        """Extract readable text from plain text or Jira ADF."""

        if isinstance(body, str):
            return body.strip()

        if not isinstance(body, dict):
            return ""

        text_parts = []

        def walk(node: Any) -> None:
            if isinstance(node, list):
                for item in node:
                    walk(item)
                return

            if not isinstance(node, dict):
                return

            if node.get("type") == "text":
                value = node.get("text", "")
                if value:
                    text_parts.append(value)

            for child in node.get("content", []):
                walk(child)

        walk(body)

        return " ".join(text_parts).strip()
