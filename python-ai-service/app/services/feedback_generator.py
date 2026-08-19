"""
feedback_generator.py
---------------------
Generates final comprehensive candidate performance feedback and report
using DeepSeek API (primary) with Groq/Gemini fallback.
"""

import logging
from typing import List, Dict, Any

from app.services.llm_client import call_llm_json

logger = logging.getLogger(__name__)


def generate_feedback(qa_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate a detailed, structured performance report using DeepSeek API."""

    qa_text = ""
    for i, item in enumerate(qa_data, 1):
        qa_text += f"""
Question {i} ({item.get('difficulty', 'N/A')} – {item.get('skill', 'N/A')}):
  Q: {item.get('question', '')}
  Ideal Answer: {item.get('ideal_answer', '')}
  Candidate Answer: {item.get('candidate_answer', '')}
  Similarity Score: {item.get('score', 0):.1f}/100
"""

    prompt = f"""You are a senior technical interviewer conducting an AI-driven automated voice interview.
Evaluate the following Q&A session and produce a detailed JSON performance report.

{qa_text}

OUTPUT ONLY valid JSON:
{{
  "final_score": <integer 0-100>,
  "communication_score": <integer 0-100, assess clarity and fluency of spoken answers>,
  "technical_score": <integer 0-100, assess technical accuracy and depth>,
  "confidence_score": <integer 0-100, infer confidence from answer completeness>,
  "recommendation": "<exactly one of: Hire, On Hold, Reject>",
  "feedback_summary": "<2-3 sentence overall summary of performance>",
  "strengths": ["<strength1>", "<strength2>", "<strength3>"],
  "areas_for_improvement": ["<area1>", "<area2>"],
  "suggestions": ["<actionable suggestion1>", "<actionable suggestion2>", "<actionable suggestion3>"]
}}

Scoring rules:
- final_score >= 70 → recommendation: "Hire"
- final_score 40-69 → recommendation: "On Hold"
- final_score < 40  → recommendation: "Reject"

If candidate answered "No answer provided" for a question, penalise that question's contribution heavily.
Be honest, professional, and constructive.
"""

    try:
        messages = [
            {"role": "system", "content": "You are a senior technical interviewer. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ]
        feedback = call_llm_json(messages, temperature=0.3, max_tokens=1000)

        # ── Ensure all required fields exist ──────────────────────────────────
        feedback.setdefault("strengths", ["Participated in the interview process"])
        feedback.setdefault("areas_for_improvement", ["Provide more detailed answers"])
        feedback.setdefault("suggestions", ["Practice explaining concepts out loud", "Review core topics"])
        feedback.setdefault("feedback_summary", "The candidate participated in the automated interview.")
        feedback.setdefault("recommendation", "On Hold")

        # Validate numeric fields
        for key in ("final_score", "communication_score", "technical_score", "confidence_score"):
            if key not in feedback or not isinstance(feedback[key], (int, float)):
                if key == "final_score":
                    scores = [item.get("score", 0) for item in qa_data]
                    feedback[key] = round(sum(scores) / len(scores), 1) if scores else 0
                else:
                    feedback[key] = feedback.get("final_score", 0)

        # Ensure recommendation matches score
        score = feedback["final_score"]
        if score >= 70:
            feedback["recommendation"] = "Hire"
        elif score >= 40:
            feedback["recommendation"] = "On Hold"
        else:
            feedback["recommendation"] = "Reject"

        logger.info(
            f"[DeepSeek] Feedback generated: score={feedback['final_score']}, "
            f"comm={feedback['communication_score']}, tech={feedback['technical_score']}, "
            f"conf={feedback['confidence_score']}, rec={feedback['recommendation']}"
        )
        return feedback

    except Exception as e:
        logger.error(f"Feedback generation failed: {e} — using fallback")
        return _fallback_feedback(qa_data)


def _fallback_feedback(qa_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    scores = [item.get("score", 0) for item in qa_data]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    if avg_score >= 70:
        recommendation = "Hire"
    elif avg_score >= 40:
        recommendation = "On Hold"
    else:
        recommendation = "Reject"

    return {
        "final_score": avg_score,
        "communication_score": round(avg_score * 0.9),
        "technical_score": avg_score,
        "confidence_score": round(avg_score * 0.85),
        "recommendation": recommendation,
        "feedback_summary": (
            "The candidate completed the automated interview. "
            "Detailed AI analysis was unavailable; scores are based on question responses."
        ),
        "strengths": [
            "Participated in the full interview",
            "Demonstrated willingness to answer questions",
        ],
        "areas_for_improvement": [
            "Provide more detailed technical explanations",
            "Use concrete real-world examples in answers",
        ],
        "suggestions": [
            "Practice speaking answers aloud for technical topics",
            "Review fundamental concepts in your skill areas",
            "Use the STAR method (Situation, Task, Action, Result) for answer structure",
        ],
    }
