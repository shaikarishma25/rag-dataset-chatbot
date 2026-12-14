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
    if not covered(q, row):
        return "unsupported detail"
    return None


# Fail closed on unknown qualifiers. Each FAQ permits a small set of
# paraphrases in addition to words present in its own question and answer.
FILLER = set("""
a an the is are was be do does did can could would should must have has i my me
we us our you your they their it there this that of to from in on at by for with
about and or please tell know want need required require requirements mit first
year undergraduate admissions admission applicant applicants student students
""".split())

# Required topic pattern and additional supported vocabulary, keyed by CSV ID.
SCOPE = {
    "1": (r"fees?|costs?|price|charge", "apply costs cost price charge charges fees applying much amount available offers offer"),
    "2": (r"early|ea", "ea due date submit apply applications last day"),
    "3": (r"regular|ra", "ra due date submit apply applications last day"),
    "4": (r"recommendations?|letters?", "submit provide send recommendations letter teacher many number"),
    "5": (r"transcripts?", "transcript schools colleges provide include"),
    "6": (r"portfolios?", "portfolios compulsory necessary include where"),
    "7": (r"interviews?", "interviews unavailable if cannot get offered hurt chances"),
    "8": (r"apply|applications", "many times applications allowed submit per"),
    "9": (r"early|ea", "ea decision will hear back released results announced date get"),
    "10": (r"regular|ra", "ra decision will hear back released results announced date get"),
    "11": (r"tests?|sat|act", "test exams entrance submit standardized mandatory"),
    "12": (r"paper|digital", "submit accepted result scores score format formats"),
    "13": (r"sat|act", "scores minimum lowest cut off marks"),
    "14": (r"ielts", "band marks scores recommended minimum needed"),
    "15": (r"report|submit|send", "submit send tests results score sat act where"),
    "16": (r"writing|science", "mandatory compulsory optional section"),
}


def words(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


def covered(question, row):
    rule = SCOPE.get(row["id"])
    if not rule:
        return False
    topic, synonyms = rule
    tokens = words(question)
    if not any(re.fullmatch(topic, token) for token in tokens):
        return False

    # An amount does not explain a procedure, eligibility or a payment method.
    if row["id"] == "1" and "how" in tokens and "much" not in tokens:
        return False
    if row["id"] == "1" and "waiver" in tokens and tokens & {"much", "cost", "price"}:
        return False
    if row["id"] == "4" and "how" in tokens and "many" not in tokens:
        return False
    if row["id"] == "8" and "how" in tokens and not tokens & {"often", "many"}:
        return False
    if "how" in tokens and row["id"] not in {"1", "4", "8", "15"}:
        return False
    if "when" in tokens and row["id"] not in {"2", "3", "9", "10"}:
        return False
    if "where" in tokens and row["id"] not in {"6", "15"}:
        return False
    evidence = words(row["question"] + " " + row["answer"])
    allowed = evidence | FILLER | set(synonyms.split()) | {"what", "which"}
    return tokens <= allowed
