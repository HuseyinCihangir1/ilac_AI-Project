import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import os
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import PROSPEKTUS_DIR
from backend.services.ollama_service import ollama_service

logger = logging.getLogger(__name__)


class RAGDocumentChunk:
    def __init__(self, filename: str, title: str, content: str):
        self.filename = filename
        self.title = title
        self.content = content.strip()

    def __repr__(self):
        return f"<Chunk {self.filename}: {self.title}>"


class RAGService:
    def __init__(self, data_dir: Path = PROSPEKTUS_DIR):
        self.data_dir = Path(data_dir)
        self.chunks: List[RAGDocumentChunk] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.reload_documents()

    def reload_documents(self):
        """Scans the prospectuses folder and indexes all text/pdf files."""
        self.chunks = []
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)

        for file_path in self.data_dir.glob("*"):
            if file_path.suffix.lower() == ".txt":
                self._load_txt_file(file_path)
            elif file_path.suffix.lower() == ".pdf":
                self._load_pdf_file(file_path)

        if self.chunks:
            corpus = [f"{c.title}\n{c.content}" for c in self.chunks]
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True
            )
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
            logger.info(f"RAG Service indexed {len(self.chunks)} chunks from {self.data_dir}.")
        else:
            self.vectorizer = None
            self.tfidf_matrix = None
            logger.warning("No prospectus documents found to index.")

    def _load_txt_file(self, file_path: Path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_text = f.read()
            self._split_into_chunks(file_path.name, raw_text)
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")

    def _load_pdf_file(self, file_path: Path):
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                full_text = "\n".join([page.extract_text() or "" for page in pdf.pages])
            self._split_into_chunks(file_path.name, full_text)
        except Exception as e:
            logger.warning(f"Could not parse PDF {file_path.name}: {e}")

    def _split_into_chunks(self, filename: str, text: str):
        """Splits prospectus into logical sections (titles and paragraphs)."""
        # Split by empty lines or double newlines
        sections = re.split(r"\n\s*\n", text)
        doc_title = filename.replace(".txt", "").replace(".pdf", "").upper()

        current_title = doc_title
        for sec in sections:
            sec_clean = sec.strip()
            if not sec_clean:
                continue

            # Check if this section looks like a header (e.g. "NE İÇİN KULLANILIR?")
            first_line = sec_clean.split("\n")[0]
            if ":" in first_line or "?" in first_line or first_line.isupper():
                current_title = f"{doc_title} - {first_line[:40]}"

            self.chunks.append(RAGDocumentChunk(
                filename=filename,
                title=current_title,
                content=sec_clean
            ))

    def search(self, query: str, top_k: int = 3) -> List[Tuple[RAGDocumentChunk, float]]:
        """Finds top_k relevant chunks for the given user query."""
        if not self.chunks or self.vectorizer is None or self.tfidf_matrix is None:
            return []

        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        # Sort indices by descending score
        ranked_indices = np.argsort(scores)[::-1]
        results = []
        for idx in ranked_indices[:top_k]:
            score = float(scores[idx])
            # Include if there is some relevance
            if score > 0.02:
                results.append((self.chunks[idx], score))

        # If zero matches found through TF-IDF, do simple keyword search fallback
        if not results:
            words = set(query.lower().split())
            for chunk in self.chunks:
                chunk_lower = (chunk.title + " " + chunk.content).lower()
                matches = sum(1 for w in words if len(w) > 2 and w in chunk_lower)
                if matches > 0:
                    results.append((chunk, float(matches)))
            results = sorted(results, key=lambda x: x[1], reverse=True)[:top_k]

        return results

    def answer_question(self, question: str, history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Retrieves relevant prospectus information and generates an elderly-friendly
        Turkish response using Ollama Qwen2.5:1.5b (with safe local fallback).
        """
        relevant_chunks = self.search(question, top_k=3)
        sources = list(dict.fromkeys([c.filename for c, _ in relevant_chunks]))

        if relevant_chunks:
            context_blocks = [f"[{c.title}]\n{c.content}" for c, _ in relevant_chunks]
            context = "\n\n---\n\n".join(context_blocks)
        else:
            context = "Kayıtlı prospektüslerde bu soruyla doğrudan eşleşen özel bir metin bulunamadı."

        system_prompt = (
            "Sen 'İlaçAI' İlaç Takip ve Sağlık Bilgi Asistanısın. "
            "Hedef kitlen 60 yaş ve üzeri kıymetli büyüklerimizdir. "
            "Üslubun: Son derece nazik, saygılı, samimi, net ve anlaşılır olmalı. "
            "Karmaşık tıbbi terimler yerine herkesin anlayabileceği sade bir Türkçe kullan. "
            "Cevaplarında önemli kuralları (örn: MUTLAKA TOK KARNINA, GÜNDE EN FAZLA 2 KEZ) büyük harflerle vurgula. "
            "Asla uydurma bilgi verme. Sana verilen prospektüs bilgilerine dayan. "
            "Cevabının en sonunda mutlaka '⚠️ Hatırlatma: İlaçlarınızla ilgili en doğru ve kesin kararı daima sizi takip eden hekiminiz ve eczacınız verir.' uyarısını ekle."
        )

        user_prompt = (
            f"AŞAĞIDAKİ İLAÇ PROSPEKTÜS BİLGİLERİNİ KULLANARAK KULLANICININ SORUSUNA CEVAP VER:\n\n"
            f"{context}\n\n"
            f"KULLANICI SORUSU: {question}\n\n"
            f"Lütfen yaşlı bireylerin rahat okuyabileceği şekilde kısa paragraflar ve gerekirse madde işaretleriyle yanıtla:"
        )

        # Call local Ollama Qwen model
        ai_response = ollama_service.generate_chat_response(
            prompt=user_prompt,
            system_prompt=system_prompt
        )

        # If Ollama responded, return it
        if ai_response:
            return {
                "question": question,
                "answer": ai_response,
                "sources": sources
            }

        # Resilient fallback if Ollama service is unavailable/loading
        fallback_answer = self._generate_fallback_answer(question, relevant_chunks)
        return {
            "question": question,
            "answer": fallback_answer,
            "sources": sources
        }

    def _generate_fallback_answer(self, question: str, chunks: List[Tuple[RAGDocumentChunk, float]]) -> str:
        """Friendly fallback response extracted directly from indexed prospectuses."""
        if not chunks:
            available_names = [f.stem.capitalize() for f in self.data_dir.glob("*.txt")]
            names_str = ", ".join(available_names) if available_names else "Parol, Paxera, Aprol, Glifor, Coraspin"
            return (
                "Merhaba. Sorduğunuz soruya ait prospektüs kaydı sistemde bulunamadı.\n\n"
                f"Sistemde şu an taranabilen prospektüsler: **{names_str}**.\n\n"
                "Lütfen bu ilaçlardan biri hakkında soru sorabilir veya yeni bir prospektüs ekleyebilirsiniz.\n\n"
                "⚠️ Hatırlatma: İlaçlarınızla ilgili en doğru kararı daima doktorunuza ve eczacınıza danışarak alınız."
            )

        best_chunk, _ = chunks[0]
        summary = (
            f"Merhaba. İlgili ilacın ({best_chunk.filename}) prospektüsünden derlenen önemli bilgi aşağıdadır:\n\n"
            f"📋 **{best_chunk.title}**:\n"
            f"{best_chunk.content}\n\n"
            f"⚠️ **Önemli Hatırlatma**: İlaç kullanımı konusunda en doğru ve kişisel bilgiyi daima doktorunuz veya eczacınız vermelidir."
        )
        return summary


# Singleton instance
rag_service = RAGService()
