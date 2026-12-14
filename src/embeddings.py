from sentence_transformers import SentenceTransformer

from .data_loader import ROOT

EMBED = "sentence-transformers/all-MiniLM-L6-v2"


def location(name):
    local = ROOT / ".models" / name.split("/")[-1]
    return str(local) if (local / "model.safetensors").exists() else name


class Embeddings:
    def __init__(self):
        self.model = SentenceTransformer(location(EMBED), device="cpu")

    def encode(self, texts):
        return self.model.encode(texts, normalize_embeddings=True)
