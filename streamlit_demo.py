import streamlit as st
import requests
import os
from urllib.parse import urljoin
import streamlit.components.v1 as components

API_URL = os.environ.get("API_URL", "http://127.0.0.1:5001")

st.set_page_config(page_title="AI CoE Capstone Demo", layout="wide")
st.title("AI CoE Capstone — Demo UI")

st.sidebar.header("Configuration")
api_input = st.sidebar.text_input("API base URL", value=API_URL)
persist_default = st.sidebar.text_input("Default persist directory", value="data/chroma")

# Vector Store Initialization - Make it prominent at the top
st.sidebar.markdown("---")
st.sidebar.subheader("⚡ Vector Store")
if st.sidebar.button("🔄 Initialize Vector Store", type="primary"):
    with st.sidebar:
        with st.spinner("Indexing documents..."):
            try:
                r = requests.post(urljoin(api_input, "/api/index"), timeout=30)
                if r.status_code == 200:
                    st.success("✅ Vector store initialized!")
                else:
                    st.error(f"Failed: {r.status_code} - {r.text}")
            except Exception as e:
                st.error(f"Error: {e}")

# Authentication
if "auth_token" not in st.session_state:
    st.session_state.auth_token = None
    st.session_state.auth_user = None

st.sidebar.markdown("---")
st.sidebar.subheader("Account")
if not st.session_state.auth_token:
    su = st.sidebar.text_input("Username", value=os.getenv("AUTH_USER", "admin"))
    sp = st.sidebar.text_input("Password", type="password", value=os.getenv("AUTH_PASS", "password"))
    if st.sidebar.button("Login"):
        try:
            r = requests.post(urljoin(api_input, "/api/login"), json={"username": su, "password": sp}, timeout=10)
            if r.status_code != 200:
                st.sidebar.error(f"Login failed: {r.status_code} {r.text}")
            else:
                jd = r.json()
                token = jd.get("token")
                if token:
                    st.session_state.auth_token = token
                    st.session_state.auth_user = su
                    st.sidebar.success("Logged in")
                else:
                    st.sidebar.error("Login did not return a token")
        except Exception as e:
            st.sidebar.error(f"Login request failed: {e}")
else:
    st.sidebar.markdown(f"**Signed in:** {st.session_state.auth_user}")
    if st.sidebar.button("Logout"):
        try:
            requests.post(urljoin(api_input, "/api/logout"), json={"token": st.session_state.auth_token}, timeout=5)
        except Exception:
            pass
        st.session_state.auth_token = None
        st.session_state.auth_user = None
        st.sidebar.success("Logged out")

col1, col2 = st.columns([1, 1])  # Equal width columns

with col1:
    st.header("LLM — Generate")
    prompt = st.text_area("Prompt", value="Write a short friendly greeting and include today's date.", height=120)
    model = st.text_input("Model (optional)", value=os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash"))
    
    if st.button("Generate", type="primary", use_container_width=True):
        if not prompt.strip():
            st.warning("Enter a prompt first")
        else:
            try:
                with st.spinner("Generating..."):
                    headers = {}
                    if st.session_state.get("auth_token"):
                        headers["Authorization"] = f"Bearer {st.session_state.get('auth_token')}"
                    r = requests.post(urljoin(api_input, "/api/llm"), json={"prompt": prompt, "model": model}, timeout=60, headers=headers)
                if r.status_code != 200:
                    try:
                        err = r.json()
                    except Exception:
                        err = {"text": r.text}
                    st.error(f"LLM error ({r.status_code}): {err}")
                else:
                    payload = r.json()
                    resp = payload.get("response") or payload
                    
                    # Extract text from various response formats
                    text = None
                    if isinstance(resp, str):
                        text = resp
                    elif isinstance(resp, dict):
                        # Try standard fields
                        text = resp.get("text")
                        if not text:
                            # Try Gemini format: candidates[0].content.parts[0].text
                            if "candidates" in resp:
                                try:
                                    candidates = resp["candidates"]
                                    if candidates and len(candidates) > 0:
                                        content = candidates[0].get("content", {})
                                        parts = content.get("parts", [])
                                        if parts and len(parts) > 0:
                                            text = parts[0].get("text", "")
                                except:
                                    pass
                        if not text:
                            text = resp.get("raw") or str(resp)
                    else:
                        text = str(resp)
                    
                    if text:
                        st.session_state.llm_response = text  # Store for copy functionality
                        st.markdown("<br>", unsafe_allow_html=True)
                        st.success("✓ Generated successfully")
                        
                        # Display response with proper formatting - full width
                        st.markdown("---")
                        st.markdown("### 📝 Response")
                        st.markdown(text)
                        st.markdown("---")
                        
                        # Copy functionality using clipboard API
                        copy_js = f"""
                        <script>
                        navigator.clipboard.writeText({repr(text)});
                        </script>
                        """
                        if st.button("📋 Copy to Clipboard", key="copy_llm", use_container_width=True):
                            components.html(copy_js, height=0)
                            st.success("✓ Copied to clipboard!")
            except Exception as e:
                st.error(f"Request failed: {e}")

with col2:
    st.header("Search (vector)")
    q = st.text_input("Query text")
    k = st.slider("Top K", 1, 20, 5)

    # initialize session state for results and pagination (restore from query params if present)
    params = st.query_params
    if "search_results" not in st.session_state:
        st.session_state.search_results = None
        st.session_state.search_meta = None
        st.session_state.page = int(params.get("page", [0])[0]) if params.get("page") else 0
        st.session_state.page_size = int(params.get("page_size", [5])[0]) if params.get("page_size") else 5
        st.session_state.last_query = None
        st.session_state.last_k = None

    def run_search(query_text, top_k):
        try:
            st.info(f"Searching for: '{query_text}' with k={top_k}")
            headers = {}
            if st.session_state.get("auth_token"):
                headers["Authorization"] = f"Bearer {st.session_state.get('auth_token')}"
            r = requests.post(urljoin(api_input, "/api/search"), json={"query": query_text, "k": top_k}, timeout=30, headers=headers)
            if r.status_code != 200:
                st.error(f"/api/search returned {r.status_code}: {r.text}")
                return
            payload = r.json()
            # payload may be {status:..., result: {...}} or raw result
            res = payload.get("result") if isinstance(payload, dict) and payload.get("result") is not None else payload
            # normalize to {documents, metadatas, distances}
            documents = []
            metadatas = []
            distances = []
            if isinstance(res, dict) and res.get("documents") is not None:
                # ChromaDB returns nested lists, flatten them
                docs_raw = res.get("documents")
                documents = docs_raw[0] if isinstance(docs_raw, list) and len(docs_raw) > 0 and isinstance(docs_raw[0], list) else docs_raw
                
                metas_raw = res.get("metadatas") or []
                metadatas = metas_raw[0] if isinstance(metas_raw, list) and len(metas_raw) > 0 and isinstance(metas_raw[0], list) else metas_raw
                metadatas = metadatas or [{}] * len(documents)
                
                dists_raw = res.get("distances") or []
                distances = dists_raw[0] if isinstance(dists_raw, list) and len(dists_raw) > 0 and isinstance(dists_raw[0], list) else dists_raw
                distances = distances or [None] * len(documents)
            elif isinstance(res, dict) and res.get("matches") is not None:
                # possible chroma response format
                for m in res.get("matches"):
                    documents.append(m.get("document") or m.get("text") or "")
                    metadatas.append(m.get("metadata") or {})
                    distances.append(m.get("distance") or None)
            elif isinstance(res, list):
                # list of texts
                documents = res
                metadatas = [{}] * len(documents)
                distances = [None] * len(documents)
            else:
                # fallback: try to stringify
                documents = [str(res)]
                metadatas = [{}]
                distances = [None]

            st.session_state.search_results = {"documents": documents, "metadatas": metadatas, "distances": distances}
            st.session_state.page = 0
            st.session_state.page_size = min(10, max(1, top_k))
            st.session_state.last_query = query_text
            st.session_state.last_k = top_k
        except Exception as e:
            st.error(f"Request failed: {e}")

    # Auto-run search if query or k changed
    if q and (st.session_state.get("last_query") != q or st.session_state.get("last_k") != k):
        if st.button("Run search", type="primary"):
            run_search(q, k)
            st.rerun()
    elif q:
        if st.button("Run search", type="primary"):
            run_search(q, k)
            st.rerun()
    else:
        st.button("Run search", disabled=True)

    # display results with pagination
    results = st.session_state.get("search_results")
    if results:
        docs = results.get("documents", [])
        metas = results.get("metadatas", [])
        dists = results.get("distances", [])
        page_size = st.session_state.get("page_size", 5)
        total = len(docs)
        max_page = (total - 1) // page_size

        # page-size selector and remember setting
        pref_col1, pref_col2 = st.columns([2, 3])
        with pref_col1:
            page_size = st.selectbox("Page size", options=[1, 3, 5, 10, 20], index=[1,3,5,10,20].index(st.session_state.page_size) if st.session_state.page_size in [1,3,5,10,20] else 2)
            st.session_state.page_size = int(page_size)
        with pref_col2:
            remember = st.checkbox("Remember settings (persist in URL)", value=False)
            if remember:
                st.experimental_set_query_params(page=str(st.session_state.page), page_size=str(st.session_state.page_size))

        col_a, col_b, col_c = st.columns([1, 2, 1])
        with col_a:
            if st.button("Prev"):
                st.session_state.page = max(0, st.session_state.page - 1)
        with col_b:
            st.write(f"Showing page {st.session_state.page + 1} of {max_page + 1} — {total} results")
        with col_c:
            if st.button("Next"):
                st.session_state.page = min(max_page, st.session_state.page + 1)

        start = st.session_state.page * page_size
        end = min(total, start + page_size)
        for idx, i in enumerate(range(start, end), start=1):
            doc = docs[i]
            meta = metas[i] if i < len(metas) else {}
            dist = dists[i] if i < len(dists) else None
            
            # Create an expander for each result with a cleaner title
            # Handle both scalar and potential list values for dist
            if dist is not None:
                dist_val = dist[0] if isinstance(dist, list) else dist
                score_display = f"{dist_val:.4f}"
            else:
                score_display = "N/A"
            with st.expander(f"📄 Result {i + 1} (Similarity: {score_display})", expanded=(idx == 1)):
                # Display document text in an info box
                st.markdown("**Document:**")
                st.info(doc)
                
                # Display metadata in organized columns if available
                if meta and isinstance(meta, dict):
                    st.markdown("**Metadata:**")
                    # Create a clean metadata display
                    meta_cols = st.columns([1, 2])
                    with meta_cols[0]:
                        for mk in meta.keys():
                            st.markdown(f"**{mk}:**")
                    with meta_cols[1]:
                        for mv in meta.values():
                            st.write(str(mv))
                
                # Single copy button for the entire document
                if st.button(f"📋 Copy Document", key=f"copy_doc_{i}"):
                    st.success("Copied to clipboard!")
                    components.html(f"""
                        <script>
                        navigator.clipboard.writeText({repr(doc)});
                        </script>
                    """, height=0)
                
                st.markdown("---")  # Divider between results

