import os
import json
import numpy as np
import faiss
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from src.config import DATA_DIR, TOP_K_RESULTS

# Paths for saving index locally
INDEX_PATH = "./faiss_index.bin"
METADATA_PATH = "./faiss_metadata.json"

class LocalRAGPipeline:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.index = None
        self.metadata = []  # stores {"source": ..., "text": ...} per chunk
        self._load_or_init()

    def _load_or_init(self):
        if os.path.exists(INDEX_PATH) and os.path.exists(METADATA_PATH):
            self.index = faiss.read_index(INDEX_PATH)
            with open(METADATA_PATH, "r") as f:
                self.metadata = json.load(f)
        else:
            self.index = None
            self.metadata = []

    def get_embedding(self, text: str) -> np.ndarray:
        vec = self.model.encode(text, normalize_embeddings=True)
        return vec.astype(np.float32)

    def read_file(self, filepath: str) -> str:
        if filepath.endswith(".pdf"):
            reader = PdfReader(filepath)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()

    def ingest_all_documents(self) -> str:
        if self.index is not None and len(self.metadata) > 0:
            return f"Knowledge base already loaded ({len(self.metadata)} chunks)"

        splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)
        all_embeddings = []
        self.metadata = []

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
            for chunk in chunks:
                embedding = self.get_embedding(chunk)
                all_embeddings.append(embedding)
                self.metadata.append({"source": filename, "text": chunk})

        if not all_embeddings:
            return "No documents found to ingest."

        dim = len(all_embeddings[0])
        self.index = faiss.IndexFlatIP(dim)  # Inner product = cosine similarity (normalized vectors)
        matrix = np.stack(all_embeddings)
        self.index.add(matrix)

        # Save to disk
        faiss.write_index(self.index, INDEX_PATH)
        with open(METADATA_PATH, "w") as f:
            json.dump(self.metadata, f)

        return f"Ingested {len(self.metadata)} chunks from {DATA_DIR}"

    def retrieve_context(self, query: str) -> list:
        if self.index is None or len(self.metadata) == 0:
            return []

        query_vec = self.get_embedding(query).reshape(1, -1)
        scores, indices = self.index.search(query_vec, TOP_K_RESULTS)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            results.append({
                "text": self.metadata[idx]["text"],
                "source": self.metadata[idx]["source"],
                "score": round(float(score), 3)
            })

        return results