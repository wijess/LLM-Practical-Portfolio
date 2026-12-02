from langchain_ollama import ChatOllama
from ingest import get_vectorstore

db = get_vectorstore()
retriever = db.as_retriever(search_kwargs={"k": 4})
llm = ChatOllama(model="llama3.2:3b", temperature=0)

PROMPT = """You are a university assistant. Answer ONLY using the context below.
If the answer is not in the context, say "I could not find this in the provided documents."

Context:
{context}

Question: {question}
Answer:"""

def answer(question):
    docs = retriever.invoke(question)
    context = "\n\n".join(d.page_content for d in docs)
    reply = llm.invoke(PROMPT.format(context=context, question=question))
    sources = sorted({f"{d.metadata.get('filename', '?')} (page {d.metadata.get('page', 0) + 1})" for d in docs})
    return reply.content, sources
