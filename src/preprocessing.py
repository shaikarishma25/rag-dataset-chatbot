def clean_records(df):
    cols = ["id", "question", "answer", "source"]
    df = df[cols].apply(lambda col: col.str.strip())
    df = df[df.ne("").all(axis=1)].drop_duplicates(["question", "answer"])
    if df.empty or df.id.duplicated().any() or df.question.duplicated().any():
        raise ValueError("Check for missing records or conflicting FAQs.")
    return df.to_dict("records")


def prepare_documents(rows):
    return [row["question"] + " " + row["answer"] for row in rows]
