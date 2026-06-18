import os
import json
import time
from google import genai
from google.genai import types
from src.config import GEMINI_API_KEY, GEMINI_MODEL, CONFIDENCE_THRESHOLD, ESCALATION_KEYWORDS


def check_sensitive_topic(user_query: str) -> bool:
    query_lower = user_query.lower()
    return any(keyword in query_lower for keyword in ESCALATION_KEYWORDS)


def generate_adaptive_response(user_query: str, persona: str, context_chunks: list) -> dict:
    best_score = max([c["score"] for c in context_chunks]) if context_chunks else 0.0
    is_sensitive = check_sensitive_topic(user_query)

    if best_score < CONFIDENCE_THRESHOLD or not context_chunks or is_sensitive:
        reason = "sensitive billing/legal topic detected" if is_sensitive else "low retrieval confidence"
        return {
            "escalated": True,
            "escalation_reason": reason,
            "response": (
                "I understand your concern and I want to help. "
                "This issue requires personal attention from our specialist team. "
                "I'm escalating this to a human support agent who will contact you shortly."
            ),
            "handoff_summary": generate_handoff_summary(user_query, persona, context_chunks, reason)
        }

    # Build persona-specific instructions
    if persona == "Technical Expert":
        persona_instructions = (
            "You are a Senior Systems Engineer providing technical support. "
            "Give detailed root-cause analysis, exact configuration steps, code examples where relevant, "
            "and structured troubleshooting steps. Be precise and technical."
        )
    elif persona == "Frustrated User":
        persona_instructions = (
            "You are an empathetic Customer Care Specialist. "
            "Start with warm acknowledgment of their frustration. "
            "Use simple language, short bullet points, and reassuring tone. "
            "No technical jargon. Focus on quick actionable steps."
        )
    else:  # Business Executive
        persona_instructions = (
            "You are a Client Relations Director. "
            "Be concise and professional. Focus on business impact and resolution timeline. "
            "Skip technical details. Use 3-4 sentences maximum."
        )

    context_text = "\n\n".join([f"[Source: {c['source']}]\n{c['text']}" for c in context_chunks])

    full_system_prompt = (
        f"{persona_instructions}\n\n"
        "RULES:\n"
        "- Answer ONLY using the provided context documents below.\n"
        "- Do not make up any information not in the documents.\n"
        "- Be helpful and complete.\n\n"
        f"CONTEXT DOCUMENTS:\n{context_text}"
    )

    # Try API with retry logic
    for attempt in range(3):
        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=user_query,
                config=types.GenerateContentConfig(
                    system_instruction=full_system_prompt,
                    temperature=0.2
                )
            )
            return {
                "escalated": False,
                "escalation_reason": None,
                "response": response.text,
                "handoff_summary": None
            }
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                wait = (2 ** attempt) * 10
                time.sleep(wait)
                continue
            # For other errors, use fallback
            break

    # Fallback response when API completely unavailable
    fallback = _build_fallback_response(persona, context_chunks, user_query)
    return {
        "escalated": False,
        "escalation_reason": None,
        "response": fallback,
        "handoff_summary": None
    }


def _build_fallback_response(persona: str, context_chunks: list, query: str) -> str:
    """Build a response from context chunks without calling the API."""
    if not context_chunks:
        return "I couldn't find relevant information for your query. Please contact support directly."

    best_chunk = max(context_chunks, key=lambda x: x["score"])
    content = best_chunk["text"]

    if persona == "Frustrated User":
        return (
            f"I'm sorry you're experiencing this issue. Here's what I found that should help:\n\n"
            f"{content}\n\n"
            f"If this doesn't resolve your issue, please reach out and we'll get you sorted right away."
        )
    elif persona == "Business Executive":
        return f"Based on our documentation: {content[:300]}... Please contact your account manager for a detailed resolution timeline."
    else:
        return f"Based on the technical documentation:\n\n{content}\n\nSource: {best_chunk['source']}"


def generate_handoff_summary(user_query: str, persona: str, context_chunks: list, reason: str) -> str:
    handoff_data = {
        "persona": persona,
        "detected_issue": user_query[:150] + ("..." if len(user_query) > 150 else ""),
        "escalation_reason": reason,
        "retrieved_sources": [c["source"] for c in context_chunks],
        "confidence_score": round(max([c["score"] for c in context_chunks]) if context_chunks else 0.0, 3),
        "attempted_steps": [
            "AI persona detection",
            "Knowledge base semantic search",
            "Adaptive response generation attempted"
        ],
        "recommended_action": "Human agent should review account directly and contact customer within 1 business hour."
    }
    return json.dumps(handoff_data, indent=2)
