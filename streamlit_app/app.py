import os

import requests
import streamlit as st

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

st.set_page_config(page_title="RAG Document Chatbot", page_icon="📚", layout="wide")

BACKEND_OK = False
try:
    requests.get(f"{API_BASE}/health", timeout=3)
    BACKEND_OK = True
except requests.RequestException:
    pass


def api_request(method: str, path: str, **kwargs):
    url = f"{API_BASE}{path}"
    resp = requests.request(method, url, timeout=600, **kwargs)
    resp.raise_for_status()
    return resp.json()


st.title("📚 RAG Document Chatbot")
st.caption("Upload documents and ask questions — answers are grounded in your files.")

if not BACKEND_OK:
    st.error(f"Backend is unreachable at {API_BASE}. Start it with `uvicorn app.main:app --reload`.")
    st.stop()

if not st.session_state.get("session_id"):
    st.session_state.session_id = api_request("POST", "/api/session")["session_id"]
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Session")
    st.code(st.session_state.session_id, language=None)
    st.header("Upload documents")
    uploaded = st.file_uploader(
        "PDF, DOCX or TXT",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )
    if uploaded and st.button("Process files", type="primary"):
        for f in uploaded:
            with st.spinner(f"Ingesting {f.name}..."):
                try:
                    res = api_request(
                        "POST",
                        "/api/documents/upload",
                        params={"session_id": st.session_state.session_id},
                        files={"file": (f.name, f.getvalue(), f.type)},
                    )
                    st.success(f"{res['filename']}: {res['chunk_count']} chunks indexed.")
                except requests.HTTPError as exc:
                    detail = exc.response.json().get("detail", str(exc))
                    st.error(f"{f.name}: {detail}")

    if st.button("Start new session"):
        st.session_state.session_id = None
        st.session_state.messages = []
        st.rerun()

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        for src in m.get("sources", []):
            with st.expander(f"Source: {src['filename']}"):
                st.text(src["text"])

if prompt := st.chat_input("Ask a question about your documents..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                history = [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages[:-1]
                ]
                res = api_request(
                    "POST",
                    "/api/chat",
                    json={
                        "session_id": st.session_state.session_id,
                        "question": prompt,
                        "history": history,
                    },
                )
            except requests.HTTPError as exc:
                detail = exc.response.json().get("detail", str(exc))
                st.error(detail)
                st.stop()

        st.markdown(res["answer"])
        for src in res["sources"]:
            with st.expander(f"Source: {src['filename']}"):
                st.text(src["text"])

    st.session_state.messages.append(
        {"role": "assistant", "content": res["answer"], "sources": res["sources"]}
    )