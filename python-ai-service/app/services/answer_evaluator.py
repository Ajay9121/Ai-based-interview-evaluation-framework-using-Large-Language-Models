"""
answer_evaluator.py
-------------------
Per-question AI evaluation using DeepSeek API (primary) with Groq and Gemini fallbacks.
"""

import json
import logging
import re
from typing import Dict, Any

from app.services.llm_client import call_llm_json

logger = logging.getLogger(__name__)


def _build_prompt(question: str, user_answer: str) -> str:
    return f"""You are a senior technical interviewer and expert evaluator conducting a professional interview panel assessment.

Your task is to rigorously evaluate the candidate's answer based ONLY on the given question.
Do NOT rely on any provided correct answer — derive expectations from your expert knowledge.

Question:
{question}

Candidate Answer:
{user_answer}

STEP 1 — Internally construct the ideal answer:
- What are the 3-5 key concepts a strong candidate must mention?
- What depth of explanation is expected at a professional level?

STEP 2 — Evaluate against these scoring criteria:
1. Accuracy (0-10): Is the concept technically correct? Penalize wrong facts heavily.
2. Completeness (0-10): Are all major points covered? Penalize omissions of key concepts.
3. Clarity (0-10): Is the explanation structured, clear, and easy to follow?

STEP 3 — Assign a Verdict based on final_score:
- 85-100 → "Excellent" (Ready for senior role)
- 65-84  → "Good" (Strong candidate)
- 40-64  → "Needs Improvement" (Average, requires coaching)
- 0-39   → "Poor" (Significant gaps in knowledge)

STEP 4 — Classify the next question type:
- "follow-up" if the answer is shallow/partial and same topic needs probing
- "clarification" if the answer contains errors that need correction
- "new" if the answer is strong and complete — ready for next topic

Scoring Rules:
- Be strict but fair — this is a panel interview
- Full marks (10/10) only for truly comprehensive, accurate, well-articulated answers
- Partial credit for partial understanding
- Be specific in feedback — mention exact missing concepts by name

Output format (MUST be valid JSON):
{{
  "accuracy": <number 0-10>,
  "completeness": <number 0-10>,
  "clarity": <number 0-10>,
  "final_score": <number 0-100, = round((accuracy + completeness + clarity) / 3 * 10)>,
  "verdict": "Excellent | Good | Needs Improvement | Poor",
  "feedback": "<2-3 sentence balanced overall evaluation of the candidate's response>",
  "strengths": "<Specific things the candidate did well — name exact concepts they got right>",
  "improvements": "<Exactly what is missing and how to improve — name missing concepts explicitly>",
  "key_concepts_missed": ["<concept1>", "<concept2>"],
  "ideal_answer_hint": "<One concise sentence summarizing what the ideal answer should have covered>",
  "question_type": "follow-up | clarification | new"
}}
"""


def _normalise(result: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure all required fields exist and are properly typed."""
    if not isinstance(result, dict):
        result = {}

    for key in ("accuracy", "completeness", "clarity"):
        val = result.get(key, 5)
        try:
            result[key] = max(0, min(10, int(val)))
        except (ValueError, TypeError):
            result[key] = 5

    # Recalculate final_score to be on 0-100
    avg = (result["accuracy"] + result["completeness"] + result["clarity"]) / 3
    result["final_score"] = round(avg * 10)

    # Derive verdict from final_score if missing
    score = result["final_score"]
    if "verdict" not in result or not result["verdict"]:
        if score >= 85:
            result["verdict"] = "Excellent"
        elif score >= 65:
            result["verdict"] = "Good"
        elif score >= 40:
            result["verdict"] = "Needs Improvement"
        else:
            result["verdict"] = "Poor"

    result.setdefault("feedback", "The candidate provided an answer.")
    result.setdefault("strengths", "Attempted to answer the question.")
    result.setdefault("improvements", "Provide a more detailed and accurate answer.")
    result.setdefault("key_concepts_missed", [])
    result.setdefault("ideal_answer_hint", "A comprehensive answer covering all core concepts is expected.")
    result.setdefault("question_type", "new")

    if not isinstance(result["key_concepts_missed"], list):
        result["key_concepts_missed"] = []

    return result


def evaluate_answer(question: str, user_answer: str) -> Dict[str, Any]:
    """
    Evaluate a single Q&A pair using DeepSeek / LLM.
    Returns a dict with: accuracy, completeness, clarity, final_score,
                         feedback, strengths, improvements.
    """
    if not user_answer or user_answer.strip().lower() in ("no answer provided", ""):
        logger.info("No answer provided — returning zero scores")
        return {
            "accuracy": 0,
            "completeness": 0,
            "clarity": 0,
            "final_score": 0,
            "verdict": "Poor",
            "feedback": "The candidate did not provide an answer to this question.",
            "strengths": "N/A",
            "improvements": "An answer must be provided to receive a score.",
            "key_concepts_missed": [],
            "ideal_answer_hint": "Please attempt to answer the question to receive evaluation.",
            "question_type": "clarification",
            "_evaluated_by": "direct_zero",
        }

    prompt = _build_prompt(question, user_answer)
    messages = [
        {"role": "system", "content": "You are a senior technical interviewer. Return only valid JSON."},
        {"role": "user", "content": prompt},
    ]

    try:
        logger.info(f"[DeepSeek] Evaluating answer for question: {question[:60]}…")
        raw_res = call_llm_json(messages, temperature=0.2, max_tokens=600)
        result = _normalise(raw_res)
        logger.info(f"[DeepSeek] Score: {result['final_score']}/100 | Verdict: {result['verdict']}")
        result["_evaluated_by"] = "deepseek"
        return result
    except Exception as e:
        logger.error(f"AI evaluation failed: {e} — returning fallback scores")
        return _fallback_eval(user_answer)


def _fallback_eval(user_answer: str) -> Dict[str, Any]:
    """Last-resort fallback when AI providers fail."""
    has_answer = bool(user_answer and len(user_answer.strip()) > 10)
    score = 5 if has_answer else 0
    return {
        "accuracy": score,
        "completeness": score,
        "clarity": score,
        "final_score": score * 10,
        "verdict": "Needs Improvement" if has_answer else "Poor",
        "feedback": "AI evaluation was temporarily unavailable. Score estimated from answer length.",
        "strengths": "Provided an answer." if has_answer else "N/A",
        "improvements": "Could not evaluate automatically. Please review manually.",
        "key_concepts_missed": [],
        "ideal_answer_hint": "Manual review recommended.",
        "question_type": "new",
        "_evaluated_by": "fallback",
    }
