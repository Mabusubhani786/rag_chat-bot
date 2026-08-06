from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from app.rag.llm import get_llm
from app.rag.retriever import retrieve

SYSTEM_PROMPT = """You are an assistant that answers questions strictly using the provided context from uploaded documents.

Instructions:
- Answer ONLY from the given context.
- If the context does not contain the answer, say "I couldn't find this information in the uploaded documents." Do not guess.
- Use concise, accurate language.
- If relevant, mention the source file name (e.g., from filename).

Context:
{context}

Conversation history:
{history}

Question: {question}
"""

_prompt_chain = None
_llm = None


def _get_llm():
    global _llm
    if _llm is None:
        _llm = get_llm()
    return _llm


def _get_prompt_chain():
    global _prompt_chain
    if _prompt_chain is None:
        prompt = PromptTemplate(
            template=SYSTEM_PROMPT,
            input_variables=["context", "history", "question"],
        )
        _prompt_chain = prompt | _get_llm() | StrOutputParser()
    return _prompt_chain


def answer_question(collection_name: str, question: str, history: list[tuple[str, str]]):
    docs = retrieve(collection_name, question)

    context = "\n\n".join(
        f"[Source: {d.metadata.get('filename', 'unknown')}]\n{d.page_content}"
        for d in docs
    )
    history_text = "\n".join(f"{role}: {content}" for role, content in history)

    answer = _get_prompt_chain().invoke(
        {"context": context, "history": history_text, "question": question}
    )

    sources = [
        {
            "filename": d.metadata.get("filename", "unknown"),
            "text": d.page_content[:400],
        }
        for d in docs
    ]
    return answer, sources