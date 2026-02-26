AI CoE Capstone - MVP

Overview
--------

Starter web app for the AI-driven experiment briefs/readouts platform (MVP skeleton).

What this contains
- `app.py` — Flask backend with endpoints (`/api/ingest`, `/api/query`, `/api/index`, `/api/search`, `/api/llm`).
- `ingest.py` — CSV ingestion helper that converts CSVs in `data/` to a consolidated JSON.
- `streamlit_demo.py` — Streamlit frontend demo UI for interacting with the backend.
- `utils.py` — helpers for loading environment variables and data files.
- `requirements.txt` — Python dependencies for local development.
- `.gitignore` — ignores `.env` and generated data files.

Setup
-----
1. Create a Python virtual environment and activate it (Windows):

```cmd
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```cmd
pip install -r requirements.txt
```

3. Ensure your Gemini API key is stored in `.env` as `GEMINI_API_KEY` (if required for LLM integration).

4. Put input CSV files in the `data/` directory (already present). File names should map to models described in the PRD:
	- `model1_campaign_definition.csv`
	- `model2_conversion_event_log.csv`
	- `model3_customer_attribute_snapshot.csv`
	- `model4_transactional_detail.csv`
	- `model5_unstructured_data.csv`

Usage
-----
### Backend (Flask)

1. Ingest CSVs to JSON (writes `data/campaign_data.json`):

```cmd
python ingest.py
```

2. Start the Flask app (development):

```cmd
python app.py
```

The backend will run at [http://127.0.0.1:5001](http://127.0.0.1:5001).


### Frontend (React/Vite)

To launch the main frontend UI:

```cmd
cd frontend2
npm install
npm run dev
```

The frontend will run at [http://localhost:5173](http://localhost:5173) by default and connect to the backend at http://127.0.0.1:5001.

### Streamlit Demo (Optional)

To launch the Streamlit demo UI:

```cmd
streamlit run streamlit_demo.py
```

You can configure the API base URL in the sidebar (default: http://127.0.0.1:5001).

API Endpoints (MVP)

API Endpoints
- `POST /api/ingest`  — trigger ingestion (same as running `ingest.py`).
- `POST /api/query`   — submit a natural language query.
- `POST /api/index`   — index `unstructured_data` (Model 5) into the vector store.
- `POST /api/search`  — semantic search over indexed unstructured data. Request body: `{ "query": "...", "k": 3 }`.
- `POST /api/llm`     — proxy to the LLM wrapper to generate text. Request body: `{ "prompt": "..." }`.

Next steps
- Implement RAG/vector indexing for `unstructured_data` (Model 5).
- Add LLM integration module using the Google Generative API and a validation layer for numeric grounding.
- Build the frontend UI and export workflows.

How indexing works (MVP):
- Put your `model5_unstructured_data.csv` in `data/` with columns `id`, `text`, and optional metadata columns.
- Run `python ingest.py` to build `data/campaign_data.json`.
- Start the backend (`python app.py`).
- Run `POST /api/index` to index Model 5 into the vector store.
- Use `POST /api/search` to retrieve top-k similar snippets for RAG.

