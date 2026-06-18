import streamlit as st
import json
from src.rag_pipeline import LocalRAGPipeline
from src.classifier import classify_customer_persona
from src.generator import generate_adaptive_response

st.set_page_config(
    page_title="Persona-Adaptive Support Agent",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Persona-Adaptive Customer Support Agent")
st.markdown("*Powered by Gemini AI + RAG + Sentence Transformers*")

# ── Load RAG pipeline (cached so it loads only once) ──────────────────────────
@st.cache_resource
def load_rag():
    return LocalRAGPipeline()

with st.spinner("Loading embedding model..."):
    rag = load_rag()

# ── Ingest documents once per session ─────────────────────────────────────────
if "ingested" not in st.session_state:
    with st.spinner("Ingesting knowledge base documents... (first time only)"):
        result = rag.ingest_all_documents()
        st.session_state.ingested = True
        st.session_state.ingest_message = result

st.success(f"✅ {st.session_state.get('ingest_message', 'Knowledge base ready')}")

# ── Sidebar info ───────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This agent automatically:
    1. **Detects your persona** (Technical/Frustrated/Executive)
    2. **Searches knowledge base** using semantic similarity
    3. **Adapts response tone** to your communication style
    4. **Escalates to human** when needed
    """)
    st.header("🧪 Try These Queries")
    st.markdown("""
    - *"My API returns 401 errors, how do I fix auth headers?"*
    - *"Nothing works! I can't login for 2 hours!"*
    - *"What is our uptime SLA and resolution timeline?"*
    - *"I demand a refund, there are duplicate charges!"*
    - *"How do I set up webhook integration?"*
    """)
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# ── Chat history ───────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

PERSONA_EMOJI = {
    "Technical Expert": "🔧",
    "Frustrated User": "😤",
    "Business Executive": "💼"
}

# Display past messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("meta"):
            meta = msg["meta"]
            c1, c2 = st.columns(2)
            emoji = PERSONA_EMOJI.get(meta.get("persona", ""), "👤")
            with c1:
                st.info(f"{emoji} **{meta['persona']}** — {meta['confidence']:.0%} confidence")
            with c2:
                st.info(f"📚 **Sources:** {', '.join(meta['sources']) if meta['sources'] else 'None'}")
            if meta.get("escalated"):
                st.error(f"🚨 **Escalated** — {meta.get('escalation_reason', '')}")
                with st.expander("📋 Human Handoff Summary (JSON)"):
                    st.code(meta["handoff_summary"], language="json")

# ── Chat input ─────────────────────────────────────────────────────────────────
if user_input := st.chat_input("Type your support question here..."):

    # Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Detecting persona..."):
            persona_result = classify_customer_persona(user_input)
            persona = persona_result["persona"]
            confidence = persona_result["confidence"]
            reasoning = persona_result["reasoning"]

        with st.spinner("Searching knowledge base..."):
            context_chunks = rag.retrieve_context(user_input)

        with st.spinner("Generating response..."):
            result = generate_adaptive_response(user_input, persona, context_chunks)

        # Display response
        st.markdown(result["response"])

        # Display metadata
        c1, c2 = st.columns(2)
        emoji = PERSONA_EMOJI.get(persona, "👤")
        with c1:
            st.info(f"{emoji} **Persona:** {persona}\n\n**Confidence:** {confidence:.0%}\n\n*{reasoning}*")
        with c2:
            sources = list(set([c["source"] for c in context_chunks]))
            scores = [f"{c['source']}: {c['score']:.2f}" for c in context_chunks]
            st.info(f"📚 **Sources:**\n" + "\n".join(scores) if scores else "No sources found")

        if result["escalated"]:
            st.error(f"🚨 **Escalated to Human Agent** — Reason: {result['escalation_reason']}")
            with st.expander("📋 Human Handoff Summary (JSON)"):
                st.code(result["handoff_summary"], language="json")

    # Save to history
    sources = list(set([c["source"] for c in context_chunks]))
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["response"],
        "meta": {
            "persona": persona,
            "confidence": confidence,
            "sources": sources,
            "escalated": result["escalated"],
            "escalation_reason": result.get("escalation_reason"),
            "handoff_summary": result.get("handoff_summary")
        }
    })
