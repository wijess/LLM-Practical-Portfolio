import streamlit as st
from ingest import ingest_pdf, list_documents
from rag_pipeline import answer

st.title("University AI Assistant")
st.caption("Ask questions based on university documents")

with st.sidebar:
    st.header("Upload your PDFs")
    files = st.file_uploader("Choose PDF files", type="pdf", accept_multiple_files=True)
    if st.button("Add to knowledge base") and files:
        for f in files:
            try:
                with st.spinner(f"Processing! {f.name}"):
                    st.success(ingest_pdf(f))
            except Exception as e:
                st.error(str(e))

    st.subheader("Indexed documents")
    for p in list_documents():
        st.write("•", p.name)

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

if q := st.chat_input("Ask your university question..."):
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)
    with st.chat_message("assistant"):
        with st.spinner("Wait a minute..."):
            a, sources = answer(q)
        st.write(a)
        st.caption("Sources: " + "; ".join(sources))
    st.session_state.messages.append({"role": "assistant", "content": a})