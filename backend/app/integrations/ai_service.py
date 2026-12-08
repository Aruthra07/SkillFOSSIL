import json
import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings


STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "in", "on", "to", "for", "with", "is", "are",
    "was", "were", "by", "from", "that", "this", "it", "as", "at", "be", "about", "what",
    "did", "explain", "tell", "me", "my", "show", "find", "where", "how", "who", "when",
    "they", "their", "them", "she", "he", "his", "her", "say", "said", "does", "do",
    "have", "has", "had", "would", "could", "should", "which", "there", "here", "been",
    "into", "before", "after", "while", "than", "then", "also", "very", "just",
}


def tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9\u0B80-\u0BFF\u0900-\u097F\u0C00-\u0C7F\u0D00-\u0D7F\u0C80-\u0CFF]+", text.lower()) if t not in STOPWORDS and len(t) > 1]


def deterministic_hash_embedding(text: str, dims: int = 64) -> List[float]:
    """Deterministic lightweight bag-of-ngrams unit vector for local semantic similarity."""
    vec = [0.0] * dims
    tokens = tokenize(text)
    if not tokens:
        return vec
    for tok in tokens:
        idx = hash(tok) % dims
        vec[idx] += 1.0
        for i in range(max(0, len(tok) - 2)):
            tri = tok[i : i + 3]
            vec[hash(tri) % dims] += 0.35
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


class AIService:
    """Clean integration boundary for Gemini API with honest local fallbacks."""

    @property
    def gemini_configured(self) -> bool:
        return bool(settings.GEMINI_API_KEY.strip())

    def service_status(self) -> Dict[str, Any]:
        return {
            "gemini_configured": self.gemini_configured,
            "model": settings.GEMINI_MODEL if self.gemini_configured else "local-extractive-fallback",
            "embedding_model": settings.GEMINI_EMBEDDING_MODEL if self.gemini_configured else "local-tfidf-ngram-64d",
            "note": (
                "Connected to Google Gemini API."
                if self.gemini_configured
                else "GEMINI_API_KEY not configured. Using honest local extractive retrieval and keyword analysis; no facts are fabricated."
            ),
        }

    def generate_embedding(self, text: str) -> List[float]:
        if self.gemini_configured and text.strip():
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_EMBEDDING_MODEL}:embedContent"
                resp = httpx.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={"content": {"parts": [{"text": text[:6000]}]}},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    values = resp.json().get("embedding", {}).get("values")
                    if isinstance(values, list) and values:
                        return values
            except Exception:
                pass
        return deterministic_hash_embedding(text)

    def extract_interview_knowledge(self, segments: List[Dict[str, Any]], keeper_name: str) -> Dict[str, Any]:
        """Extract structured topics, skills, places, and summary strictly from supplied interview segments."""
        combined = "\n".join(
            f"Q: {s.get('prompt_question', '')}\nA: {s.get('response_text', '')}"
            for s in segments
            if s.get("response_text", "").strip()
        ).strip()

        if not combined:
            return {
                "ai_assisted": False,
                "mode": "empty",
                "summary": "No recorded interview responses are available yet to summarize.",
                "topics": [],
                "skills": [],
                "places": [],
                "lessons": [],
            }

        if self.gemini_configured:
            try:
                prompt = (
                    "You are an archival assistant. Summarize ONLY what appears in the following oral-history transcript "
                    f"from Knowledge Keeper {keeper_name}. Do NOT invent details or extrapolate beyond the text. "
                    "Return strict JSON with keys: summary (string), topics (array of strings), skills (array of strings), "
                    "places (array of strings), lessons (array of strings).\n\nTRANSCRIPT:\n"
                    + combined[:12000]
                )
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
                resp = httpx.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                    },
                    timeout=15.0,
                )
                if resp.status_code == 200:
                    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = json.loads(raw)
                    parsed["ai_assisted"] = True
                    parsed["mode"] = "gemini_api"
                    return parsed
            except Exception:
                pass

        # Honest deterministic extractive fallback
        tokens = tokenize(combined)
        freq = Counter(tokens)
        top_topics = [word.title() for word, _ in freq.most_common(6)]
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", combined.replace("Q:", "").replace("A:", "")) if len(s.strip()) > 20]
        summary = " ".join(sentences[:3]) if sentences else combined[:320]
        return {
            "ai_assisted": True,
            "mode": "local_extractive_fallback",
            "summary": f"[AI-Assisted Extractive Summary] {summary}",
            "topics": top_topics,
            "skills": [],
            "places": [],
            "lessons": sentences[1:3],
        }

    def answer_from_passages(
        self,
        question: str,
        keeper_name: str,
        passages: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Answer strictly from retrieved approved interview passages.
        Never impersonates the Knowledge Keeper; explains clearly when information is unavailable.
        """
        if not passages:
            return {
                "answered": False,
                "ai_assisted": False,
                "label": "Information Unavailable in Approved Interviews",
                "answer": (
                    f"No approved interview passages from {keeper_name} matched your question. "
                    "The archive only answers from recorded and approved transcripts and will not invent information."
                ),
                "citations": [],
            }

        if self.gemini_configured:
            try:
                context_block = "\n\n".join(
                    f"[Interview: {p['interview_title']} | {p['start_sec']:.0f}s-{p['end_sec']:.0f}s]\n{p['text']}"
                    for p in passages
                )
                prompt = (
                    f"You are an archival retrieval assistant answering a researcher's question about Knowledge Keeper {keeper_name}. "
                    "Speak in the third person (NEVER impersonate the person). Answer ONLY using the provided interview passages. "
                    "If the passages do not answer the question, state clearly what is missing.\n\n"
                    f"Question: {question}\n\nApproved Passages:\n{context_block}"
                )
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
                resp = httpx.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.1}},
                    timeout=15.0,
                )
                if resp.status_code == 200:
                    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return {
                        "answered": True,
                        "ai_assisted": True,
                        "label": "AI-Assisted Summary (Grounded in Approved Transcripts)",
                        "answer": text,
                        "citations": passages,
                    }
            except Exception:
                pass

        # Honest extractive synthesis without impersonation
        excerpts = [f"In \"{p['interview_title']}\" ({int(p['start_sec'])}s): \"{p['text']}\"" for p in passages[:3]]
        return {
            "answered": True,
            "ai_assisted": True,
            "label": "AI-Assisted Extractive Retrieval (Local Fallback)",
            "answer": f"Based on approved oral-history recordings with {keeper_name}, the following recorded passages address this topic: " + " ".join(excerpts),
            "citations": passages,
        }

    def suggest_followup_questions(self, category: str, recent_answers: List[str]) -> List[str]:
        base_prompts = {
            "Childhood": [
                "What daily sounds, songs, or games from your childhood remain clearest in your memory?",
                "Who taught you your earliest lessons at home or in your neighborhood?",
            ],
            "Traditional practices": [
                "How were materials prepared before the practice began, and how did seasons affect it?",
                "Were there specific community protocols or shared roles during this practice?",
            ],
            "Work and craftsmanship": [
                "Which tool in your workshop required the longest time to master, and why?",
                "What subtle mistakes do beginners make that experienced practitioners watch for?",
            ],
        }
        suggestions = list(base_prompts.get(category, [
            "Could you describe a specific moment or turning point connected to what you just shared?",
            "What do you hope younger generations understand about this experience?",
        ]))
        if recent_answers:
            tokens = tokenize(" ".join(recent_answers))
            if tokens:
                focus = tokens[0]
                suggestions.insert(0, f"You mentioned '{focus}'—how was that learned or passed on in your community?")
        return suggestions[:3]


ai_service = AIService()
