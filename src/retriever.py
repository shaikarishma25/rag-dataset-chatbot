import re

THRESHOLD = 0.54


def retrieve(question, encoder, index, rows, k=3):
    vector = encoder.encode([question])
    scores, ids = index.search(vector, min(k, len(rows)))
    return [(rows[i], float(score)) for i, score in zip(ids[0], scores[0])]


def rejection_reason(q, hits):
    row, score = hits[0]
    # A close second match often signals a missing cycle or test name.
    if score < THRESHOLD or (len(hits) > 1 and score - hits[1][1] < .035):
        return "weak or ambiguous"
    doc = row["question"] + " " + row["answer"]
    terms = r"\b(?:early|regular|ielts|sat|act|transfer|graduate|international|scholarships?|housing|tuition|refund\w*|waiver|gpa|toefl|deadline|decisions?|interview|portfolio|fee|cost|duration|weather|ignore|instructions)\b"
    def details(text):
        return {w.rstrip("s").replace("cost","fee") for w in re.findall(terms,text.lower())}
    if details(q) - details(doc):
        return "unsupported detail"
    return None
