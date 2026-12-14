from pathlib import Path
from hashlib import sha256
import re
import threading

import faiss
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

ROOT = Path(__file__).parent
DATA = ROOT / "data/college_faq.csv"
FALLBACK = "I could not find this information in the provided dataset."
EMBED = "sentence-transformers/all-MiniLM-L6-v2"
GEN = "google/flan-t5-small"
THRESHOLD = 0.54
torch.set_num_threads(2)


def location(name):
    local = ROOT / ".models" / name.split("/")[-1]
    return str(local) if (local / "model.safetensors").exists() else name


def records():
    df = pd.read_csv(DATA, dtype=str).fillna("")
    cols = ["id", "question", "answer", "source"]
    df = df[cols].apply(lambda col: col.str.strip())
    df = df[df.ne("").all(axis=1)].drop_duplicates(["question", "answer"])
    if df.empty or df.id.duplicated().any() or df.question.duplicated().any():
        raise ValueError("Check for missing records or conflicting FAQs.")
    return df.to_dict("records")


class Chatbot:
    def __init__(self):
        self.lock = threading.Lock()
        self.rows = records()
        self.encoder = SentenceTransformer(location(EMBED), device="cpu")
        docs = [r["question"] + " " + r["answer"] for r in self.rows]
        key = sha256((EMBED + repr(docs)).encode()).hexdigest()
        path = ROOT / ".cache" / (key + ".faiss")
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            self.index = faiss.read_index(str(path))
        else:
            vectors = self.encoder.encode(docs, normalize_embeddings=True)
            self.index = faiss.IndexFlatIP(vectors.shape[1])
            self.index.add(vectors)
            faiss.write_index(self.index, str(path))
        self.tokenizer = AutoTokenizer.from_pretrained(location(GEN), use_fast=True)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(location(GEN)).eval()

    def retrieve(self, question, k=3):
        v = self.encoder.encode([question], normalize_embeddings=True)
        scores, ids = self.index.search(v, min(k, len(self.rows)))
        return [(self.rows[i], float(s)) for i, s in zip(ids[0], scores[0])]

    @torch.inference_mode()
    def ask(self, question):
        q = question.strip()
        if not q or len(q) > 300:
            return FALLBACK, None, 0., "invalid"
        with self.lock:
            hits = self.retrieve(q)
            row, score = hits[0]
            # A close second match often signals a missing cycle or test name.
            if score < THRESHOLD or (len(hits)>1 and score-hits[1][1] < .035):
                return FALLBACK, None, score, "weak or ambiguous"
            doc = row["question"] + " " + row["answer"]
            terms = r"\b(?:early|regular|ielts|sat|act|transfer|graduate|international|scholarships?|housing|tuition|refund\w*|waiver|gpa|toefl|deadline|decisions?|interview|portfolio|fee|cost|duration|weather|ignore|instructions)\b"
            def details(text):
                return {w.rstrip("s").replace("cost","fee") for w in re.findall(terms,text.lower())}
            if details(q) - details(doc):
                return FALLBACK, None, score, "unsupported detail"
            answer = row["answer"]
            prompt = (f"{q}\nCopy the correct answer from the options. "
                      f"Use only the given text. If missing choose unknown.\n"
                      f"OPTIONS:\n- {answer}\n- unknown")
            inputs = self.tokenizer(prompt, return_tensors="pt")
            output = self.model.generate(**inputs, max_new_tokens=70, do_sample=False)
            draft = self.tokenizer.decode(output[0], skip_special_tokens=True).strip()
            if draft.lower().strip(".") == "unknown":
                return FALLBACK, None, score, "model abstained"
            if draft.rstrip(".") == answer.rstrip("."):
                return draft.rstrip(".") + ".", row, score, "verified generation"
            return answer, row, score, "source quote"
