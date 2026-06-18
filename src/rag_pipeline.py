import os
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from src.config import CHROMA_DB_DIR, DATA_DIR, TOP_K_RESULTS


class LocalRAGPipeline:
    def __init__(self):
        # Local embedding model - no API key needed, runs on your machine
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        self.collection = self.chroma_client.get_or_create_collection(name="support_kb")

    def get_embedding(self, text: str) -> list:
        return self.model.encode(text).tolist()

    def read_file(self, filepath: str) -> str:
        if filepath.endswith(".pdf"):
            reader = PdfReader(filepath)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()

    def ingest_all_documents(self) -> str:
        if self.collection.count() > 0:
            return f"Knowledge base already loaded ({self.collection.count()} chunks)"

        splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)
        total_chunks = 0

        for filename in os.listdir(DATA_DIR):
            filepath = os.path.join(DATA_DIR, filename)
            if not os.path.isfile(filepath):
                continue
            if not (filename.endswith(".md") or filename.endswith(".txt") or filename.endswith(".pdf")):
                continue

            content = self.read_file(filepath)
            if not content.strip():
                continue

            chunks = splitter.split_text(content)
            for idx, chunk in enumerate(chunks):
                embedding = self.get_embedding(chunk)
                chunk_id = f"{filename}_chunk_{idx}"
                self.collection.add(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    metadatas=[{"source": filename, "chunk_index": idx}],
                    documents=[chunk]
                )
                total_chunks += 1

        return f"Ingested {total_chunks} chunks from {total_chunks} docs in {DATA_DIR}"

    def retrieve_context(self, query: str) -> list:
        query_vector = self.get_embedding(query)
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=TOP_K_RESULTS
        )

        retrieved_items = []
        if results and results.get('documents'):
            for i in range(len(results['documents'][0])):
                distance = results['distances'][0][i] if results.get('distances') else 0.5
                score = max(0.0, 1.0 - distance)
                retrieved_items.append({
                    "text": results['documents'][0][i],
                    "source": results['metadatas'][0][i]['source'],
                    "score": round(score, 3)
                })

        return retrieved_items
