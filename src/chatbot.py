import threading

import torch

from .data_loader import load_data
from .embeddings import Embeddings
from .llm import FALLBACK, LanguageModel
from .preprocessing import clean_records, prepare_documents
from .retriever import retrieve, rejection_reason
from .vector_store import build_index


class Chatbot:
    def __init__(self):
        torch.set_num_threads(2)
        self.lock = threading.Lock()
        self.rows = clean_records(load_data())
        self.encoder = Embeddings()
        self.index = build_index(prepare_documents(self.rows), self.encoder)
        self.llm = LanguageModel()

    def retrieve(self, question, k=3):
        return retrieve(question, self.encoder, self.index, self.rows, k)

    def ask(self, question):
        q = question.strip()
        if not q or len(q) > 300:
            return FALLBACK, None, 0., "invalid"
        with self.lock:
            hits = self.retrieve(q)
            row, score = hits[0]
            reason = rejection_reason(q, hits)
            if reason:
                return FALLBACK, None, score, reason
            answer, mode = self.llm.generate(q, row["answer"])
            return answer, None if answer == FALLBACK else row, score, mode
