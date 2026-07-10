import httpx
from typing import Optional
from app.agents.state import EvaluationResult
from app.core.config import get_settings

settings = get_settings()

def send_escalation(
    ticket_id: str, question: str, draft_answer: str,
    confidence: float, reasoning: str,
    evaluation: Optional[EvaluationResult] = None
):
    conf_pct = int(confidence * 100)
    emoji = "🔴" if conf_pct < 50 else "🟡"

    eval_block = []
    if evaluation:
        hall_icon = "✅" if not evaluation.hallucination_detected else "⚠️"
        qual_icon = "✅" if evaluation.quality_score >= 0.7 else "⚠️"
        eval_block = [{
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*{hall_icon} Hallucination Score:* {evaluation.hallucination_score:.0%}"},
                {"type": "mrkdwn", "text": f"*{qual_icon} Quality Score:* {evaluation.quality_score:.0%}"},
                {"type": "mrkdwn", "text": f"*📄 Retrieval Score:* {evaluation.retrieval_score:.0%}"},
                {"type": "mrkdwn", "text": f"*🎯 Confidence:* {conf_pct}%"},
            ]
        }]
        if evaluation.unsupported_claims:
            eval_block.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*⚠️ Unsupported claims:*\n" + "\n".join(f"• {c}" for c in evaluation.unsupported_claims)}
            })

    message = {
        "channel": settings.slack_escalation_channel,
        "blocks": [
            {"type": "header", "text": {"type": "plain_text", "text": f"{emoji} Escalated Ticket #{ticket_id}"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*Reason:* {reasoning}"}},
            *eval_block,
            {"type": "divider"},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*Customer question:*\n>{question}"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*AI draft answer:*\n{draft_answer}"}},
            {"type": "actions", "elements": [
                {"type": "button", "text": {"type": "plain_text", "text": "✅ Approve & Send"}, "style": "primary", "value": f"{ticket_id}|approve"},
                {"type": "button", "text": {"type": "plain_text", "text": "✏️ Edit in Zendesk"}, "url": f"https://{settings.zendesk_subdomain}.zendesk.com/agent/tickets/{ticket_id}"}
            ]}
        ]
    }

    try:
        r = httpx.post(
            "https://slack.com/api/chat.postMessage",
            json=message,
            headers={"Authorization": f"Bearer {settings.slack_bot_token}"},
            timeout=10
        )
        r.raise_for_status()
    except Exception:
        print(f"[Slack] (demo) Escalation for ticket {ticket_id} | Reason: {reasoning}")
