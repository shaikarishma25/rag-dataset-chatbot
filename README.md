# Ask Admissions

A local Python chatbot for 16 first-year admissions FAQs. It retrieves evidence before generating a reply, shows the supporting row and similarity, and keeps chat history until you clear the conversation or end the session.

## Run on Windows

If Start.cmd is supplied and the environment is ready, double-click it. If you downloaded the ZIP, extract it first. For a fresh installation, open PowerShell in the extracted folder with Python 3.12 installed and run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed in the terminal. Stop with Ctrl+C. On macOS or Linux use python3.12 -m venv .venv and replace .venv\Scripts\python.exe with .venv/bin/python. Start with `python -m streamlit run app.py` inside the activated environment.

No API key or environment variables are required. Allow internet access for the first install and the first question. Hugging Face downloads the public models into its cache unless the complete model folders already exist under .models/all-MiniLM-L6-v2 and .models/flan-t5-small. Weights and the Python environment are excluded from Git and the ZIP. Inference runs locally.

## Try it

- How much is the application fee? Expect $75 and a waiver note.
- How many recommendation letters do I need from teachers? Expect two.
- What is the weather today? Expect “I could not find this information in the provided dataset.”

Expand the answer to inspect the evidence. Ask one self-contained question at a time. The visible chat history is not included in later prompts.

## Walkthrough

1. **Choose the facts.** No CSV accompanied the brief. I wrote the short entries in [college_faq.csv](data/college_faq.csv) from MIT's public [requirements](https://mitadmissions.org/apply/firstyear/deadlines-requirements/) and [testing](https://mitadmissions.org/apply/firstyear/tests-scores/) pages. The source column identifies the page. This snapshot is for demonstration. Confirm dates on the official site before applying.
2. **Clean the table.** [data_loader.py](src/data_loader.py) reads the CSV. In [preprocessing.py](src/preprocessing.py), clean_records() uses Pandas to trim spaces, remove empty rows and duplicates, and reject conflicting questions or IDs. Each FAQ is short enough to keep the question and answer together as one chunk.
3. **[Represent meaning](src/embeddings.py).** Sentence Transformers MiniLM converts each chunk into 384 numbers. Normalizing gives every vector length one. Questions with similar meanings should point in similar directions.
4. **[Index the rows](src/vector_store.py).** FAISS stores the vectors in CSV order. An index position maps back to a row, whose ID stays visible to the user. A hash of the model name and document text selects the saved index. Editing the text triggers a rebuild.
5. **[Search](src/retriever.py).** The same encoder converts the user question into a vector. FAISS compares it with the documents using dot products. For normalized vectors these are cosine similarities. The bot retrieves three candidates and checks the best score and its lead over the runner-up. A score is not a probability.
6. **[Check coverage](src/retriever.py).** The best score must reach 0.54 and lead the next candidate by at least 0.035. Each FAQ has a topic pattern and a vocabulary for supported paraphrases. The question must match the topic and use words covered by the row, accepted synonyms or common wording. For example, the application fee row gives an amount but cannot answer whether credit cards are accepted. Unknown details and missing rules trigger a refusal.
7. **[Generate and verify](src/llm.py).** [Chatbot](src/chatbot.py) sends the question and the selected answer to FLAN-T5-small. The model can copy the evidence or abstain. The app checks the generated text against the full answer, ignoring trailing periods. A mismatch or abstention returns the refusal without a citation.
8. **Display.** [app.py](app.py) caches the model across requests. Streamlit stores each conversation separately, shows a spinner during retrieval, and lets the user clear history.
9. **Evaluate.** With the optional evaluation script, run `.\.venv\Scripts\python.exe evaluate.py` to regenerate [the test report](test_report.md). Each test specifies the expected row ID or zero for refusal. Check the actual text, citation and method. These examples help tune the system. New questions should be tested separately.
10. **Inspect the interface.** See [home](screenshots/home.png), [answer and citation](screenshots/answer.png), [paraphrase](screenshots/paraphrase.png) and [refusal](screenshots/refusal.png).

## Scope and testing

The [43 regression cases](test_report.md) include all 16 original FAQ questions, seven paraphrases and 20 unsupported requests. They check the answer and citation together. The nine additional review questions include other institutions, payment methods, waiver procedures and graduate admissions.

The scope checks are conservative. New wording can cause a valid question to be refused, and matching words do not guarantee that two questions mean the same thing. Keep CSV IDs stable and update SCOPE in src/retriever.py when changing the FAQ. Add tests for both supported questions and nearby unsupported requests.

## Troubleshooting

If the first answer takes time, let the downloads finish. For a corrupt index, close the app and remove only the generated .cache folder. If you change datasets, update the source links, qualifier checks and test cases too.
