import streamlit as st
from pathlib import Path
DATA = Path(__file__).parent / "data/college_faq.csv"

st.set_page_config(page_title="Ask Admissions", page_icon="🎓")
st.markdown("**MIT  /  FIRST-YEAR FAQ**")
st.title("Ask Admissions")
st.write("Explore application deadlines, documents and tests. Answers come only from the saved FAQ.")
st.caption("Independent student demo · Check MIT Admissions for current requirements.")


@st.cache_resource
def load(dataset):
    from rag import Chatbot
    return Chatbot()


def show(result):
    answer, row, score, mode = result
    with st.chat_message("assistant"):
        st.text(answer)
        if row:
            with st.expander(f"FAQ {row['id']}  ·  similarity {score:.3f}  ·  {mode}"):
                st.write(row["question"])
                st.text(row["answer"])
                slug = "tests-scores" if row["source"] == "tests" else "deadlines-requirements"
                st.markdown(f"[MIT Admissions](https://mitadmissions.org/apply/firstyear/{slug}/)")
        else:
            st.caption("Try a single question about a specific application cycle or test.")


history = st.session_state.setdefault("history", [])
if history:
    if st.button("Clear conversation"):
        history.clear()
        st.rerun()
    for question, result in history:
        st.chat_message("user").text(question)
        show(result)
else:
    st.divider()
    st.subheader("Try a question")
suggestion = None
if not history:
    for example in ["How much is the application fee?", "When is the Early Action application deadline?",
                    "What IELTS score do I need?"]:
        if st.button(example, use_container_width=True):
            suggestion = example
question = st.chat_input("Ask about first-year admissions", max_chars=300) or suggestion
if question:
    try:
        with st.spinner("Checking the FAQ…"):
            result = load(DATA.read_bytes()).ask(question)
    except Exception as error:
        st.error(f"Could not load or search the FAQ ({type(error).__name__}). Check the CSV and model downloads.")
    else:
        history.append((question, result))
        st.rerun()
