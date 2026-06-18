import os
import json
import time
from google import genai
from google.genai import types
from src.config import GEMINI_API_KEY, GEMINI_MODEL


def classify_customer_persona(user_message: str) -> dict:
    """
    Classifies user message into one of three personas using Gemini.
    Falls back to keyword-based classification if API fails.
    """
    # Try API first
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        system_instruction = (
            "You are a classification engine. Analyze the support message and classify "
            "it into exactly one of three personas:\n"
            "1. 'Technical Expert': Uses jargon, asks about APIs, code, configs, logs, errors, authentication.\n"
            "2. 'Frustrated User': Uses emotional language, exclamation marks, mentions urgency, complains repeatedly.\n"
            "3. 'Business Executive': Focuses on business impact, ROI, timelines, outcomes, professional tone.\n\n"
            "Return ONLY a JSON object with keys: persona, confidence (0.0 to 1.0), reasoning."
        )

        response_schema = {
            "type": "OBJECT",
            "properties": {
                "persona": {
                    "type": "STRING",
                    "enum": ["Technical Expert", "Frustrated User", "Business Executive"]
                },
                "confidence": {"type": "NUMBER"},
                "reasoning": {"type": "STRING"}
            },
            "required": ["persona", "confidence", "reasoning"]
        }

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1
            )
        )
        return json.loads(response.text)

    except Exception as e:
        error_str = str(e)
        # If quota exceeded, wait and retry once
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            time.sleep(5)
            try:
                client = genai.Client(api_key=GEMINI_API_KEY)
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                        temperature=0.1
                    )
                )
                return json.loads(response.text)
            except Exception:
                pass

        # Fallback: keyword-based classification (no API needed)
        return _fallback_classify(user_message)


def _fallback_classify(message: str) -> dict:
    """Keyword-based fallback when API is unavailable."""
    msg = message.lower()

    tech_keywords = ["api", "error", "config", "log", "authentication", "token", "endpoint",
                     "debug", "code", "server", "database", "integration", "401", "500", "sdk"]
    frustrated_keywords = ["!", "frustrated", "angry", "nothing works", "useless", "terrible",
                           "worst", "awful", "ridiculous", "unacceptable", "immediately", "urgent",
                           "hours", "days", "still not", "again", "tired"]
    exec_keywords = ["business", "impact", "timeline", "resolution", "operations", "uptime",
                     "sla", "revenue", "cost", "roi", "when will", "status", "brief"]

    tech_score = sum(1 for k in tech_keywords if k in msg)
    frustrated_score = sum(1 for k in frustrated_keywords if k in msg) + msg.count("!")
    exec_score = sum(1 for k in exec_keywords if k in msg)

    scores = {
        "Technical Expert": tech_score,
        "Frustrated User": frustrated_score,
        "Business Executive": exec_score
    }
    best = max(scores, key=scores.get)
    total = sum(scores.values()) or 1

    return {
        "persona": best,
        "confidence": round(scores[best] / total, 2),
        "reasoning": f"Keyword-based classification (API unavailable). Detected {best} pattern."
    }
