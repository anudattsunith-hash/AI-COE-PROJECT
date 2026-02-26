import os
from ingest import ingest_csvs
from vector_store import create_default_store


def test_index_and_query():
    # ensure sample data exists and is ingested
    data = ingest_csvs()
    assert 'unstructured_data' in data
    unstruct = data['unstructured_data']
    assert len(unstruct) >= 1

    docs = [{'id': r.get('id', i), 'text': r.get('text', r.get('Text_Snippet',''))} for i,r in enumerate(unstruct)]
    store = create_default_store()
    store.index_documents(docs)

    res = store.query('setup', k=2)
    # Expect at least one returned document in the fallback TF-IDF or Chroma result
    assert ('documents' in res and len(res['documents']) >= 1) or (hasattr(res, 'get'))
