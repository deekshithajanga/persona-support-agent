# 🤖 Persona-Adaptive Customer Support Agent

An intelligent AI support agent that automatically detects customer personas and adapts its response style accordingly using Gemini AI and Retrieval-Augmented Generation (RAG).

## Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Language | Python | 3.11+ |
| LLM | Google Gemini 2.0 Flash Lite | Latest |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) | 2.2+ |
| Vector DB | ChromaDB | 0.4+ |
| Text Splitting | LangChain | 0.1+ |
| UI | Streamlit | 1.30+ |
| PDF Parsing | pypdf | 3.0+ |

## Architecture

```
User Query
    │
    ▼
[Persona Classifier] ──── Gemini 2.0 Flash Lite ────► Persona Tag
    │                     (Technical / Frustrated / Executive)
    ▼
[RAG Retrieval] ─────── Sentence Transformers ───────► Top-K Chunks
    │                   ChromaDB Vector Search
    ▼
[Escalation Check] ─── Confidence Score + Keywords ──► Escalate?
    │                                                       │
    ▼ (No)                                             ▼ (Yes)
[Adaptive Response] ── Gemini + Persona Prompt ──► Human Handoff JSON
    │
    ▼
[Streamlit UI Output]
```

## Persona Detection Strategy

- **Method**: Gemini LLM with structured JSON output schema
- **Fallback**: Keyword scoring when API unavailable
- **Personas**:
  - `Technical Expert` - API jargon, error codes, config questions
  - `Frustrated User` - emotional language, urgency, exclamation marks
  - `Business Executive` - impact, timelines, ROI, concise tone

## RAG Pipeline

- **Chunking**: RecursiveCharacterTextSplitter (400 chars, 40 overlap)
- **Embeddings**: `all-MiniLM-L6-v2` (local, no API cost)
- **Vector DB**: ChromaDB persistent local storage
- **Retrieval**: Cosine similarity, top-3 chunks

## Escalation Logic

Triggered when ANY of these conditions are met:
1. Retrieval confidence score below 0.40
2. Keywords detected: refund, billing dispute, fraud, legal, lawsuit
3. No relevant chunks found in knowledge base

## Setup Instructions

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/persona-support-agent.git
cd persona-support-agent

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
copy .env.example .env       # Windows
cp .env.example .env         # Mac/Linux
# Edit .env and add your Gemini API key

# 5. Run the app
streamlit run app.py --server.fileWatcherType none
```

## Environment Variables

| Variable | Description | Where to Get |
|----------|-------------|--------------|
| `GEMINI_API_KEY` | Google Gemini API key | https://aistudio.google.com/app/apikey |

## Example Queries

1. `"My API returns 401 Unauthorized errors. How do I fix the authentication headers?"` → Technical Expert
2. `"Nothing works! I've been locked out for 2 hours and nobody is helping!"` → Frustrated User
3. `"What is our uptime SLA and when will this service issue be resolved?"` → Business Executive
4. `"How do I configure webhook integration with my PostgreSQL database?"` → Technical Expert
5. `"I demand a refund! There are duplicate charges on my account!"` → Frustrated User + **Escalation**

## Known Limitations

- Free Gemini API tier has rate limits (60 requests/minute, daily quota)
- Fallback keyword classifier used when API quota exceeded
- Knowledge base covers SaaS support domain only
- No persistent conversation memory across browser sessions

## Future Improvements

- Add multi-turn conversation memory with session storage
- Implement LangGraph workflow for more complex agent flows
- Add sentiment analysis scoring
- Build analytics dashboard for conversation insights
- Deploy to Streamlit Cloud for public access
