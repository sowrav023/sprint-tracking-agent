from collections import Counter

from src.config import Settings
from src.data_collection.jira_client import JiraClient
from src.analysis.comment_analyzer import CommentAnalyzer


settings = Settings()

client = JiraClient(
    url=settings.jira_url,
    token=settings.jira_token,
    email=settings.jira_email,
)

analyzer = CommentAnalyzer()

try:
    sprint = client.fetch_active_sprint(
        str(settings.jira_board_ids[0])
    )

    if not sprint:
        print("No active sprint found.")
    else:
        total_comments = 0
        all_findings = []

        print("Sprint:", sprint.name)
        print("Tickets:", len(sprint.issues))
        print("-" * 50)

        for issue in sprint.issues:
            comments = client.fetch_issue_comments(issue.key)

            findings = analyzer.analyze_comments(
                issue.key,
                comments,
            )

            total_comments += len(comments)
            all_findings.extend(findings)

            print(
                f"{issue.key} | "
                f"Comments: {len(comments)} | "
                f"Findings: {len(findings)}"
            )

        print("\nTOTAL COMMENTS:", total_comments)
        print("TOTAL FINDINGS:", len(all_findings))

        print("\nCATEGORY SUMMARY:")

        counts = Counter(
            finding["category"]
            for finding in all_findings
        )

        for category, count in counts.items():
            print(category, ":", count)

        print("\nTICKETS WITH FINDINGS:")

        ticket_keys = sorted({
            finding["issue_key"]
            for finding in all_findings
        })

        print(ticket_keys)

finally:
    client.session.close()