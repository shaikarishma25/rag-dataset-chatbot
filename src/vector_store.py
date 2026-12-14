from hashlib import sha256

import faiss

from .data_loader import ROOT
from .embeddings import EMBED


def build_index(docs, encoder):
    key = sha256((EMBED + repr(docs)).encode()).hexdigest()
    path = ROOT / ".cache" / (key + ".faiss")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        index = faiss.read_index(str(path))
    else:
        vectors = encoder.encode(docs)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        faiss.write_index(index, str(path))
    return index
