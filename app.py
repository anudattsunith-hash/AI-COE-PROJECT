from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import sqlite3
import json
from utils import load_env, read_campaign_data
from vector_store import create_default_store
from llm import generate_text
import hmac
import hashlib
import time
import base64
from db import init_db, get_campaigns, get_campaign, create_campaign, update_campaign, delete_campaign
import secrets
import time

load_env(os.path.join(os.path.dirname(__file__), ".env"))
# allow overriding the campaign data path for testing
CAMPAIGN_DATA_PATH = os.getenv("CAMPAIGN_DATA_PATH") or os.path.join(os.path.dirname(__file__), "data", "campaign_data.json")
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "app.db")

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes


def get_db_connection():
    """Get SQLite database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# Simple token helpers for demo purposes only.
# Token format: base64(username|ts|hmac)
_APP_SECRET = os.getenv("APP_SECRET") or os.getenv("HASH_SALT") or os.getenv("GEMINI_API_KEY")

def _make_token(username: str, ttl_seconds: int = 60 * 60 * 24):
    ts = str(int(time.time()))
    payload = f"{username}|{ts}"
    sig = hmac.new((_APP_SECRET or "").encode(), payload.encode(), hashlib.sha256).hexdigest()
    token_raw = f"{username}|{ts}|{sig}"
    return base64.urlsafe_b64encode(token_raw.encode()).decode()

def _verify_token(token: str, max_age_seconds: int = 60 * 60 * 24):
    if not token:
        return False, None
    try:
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        parts = decoded.split("|")
        if len(parts) != 3:
            return False, None
        username, ts_str, sig = parts
        payload = f"{username}|{ts_str}"
        expected = hmac.new((_APP_SECRET or "").encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            return False, None
        ts = int(ts_str)
        if abs(time.time() - ts) > max_age_seconds:
            return False, None
        return True, username
    except Exception:
        return False, None



# Simple in-memory token store for demo purposes
app.config.setdefault("auth_tokens", {})


# Try to load a persisted Chroma vector store at startup so the index
# remains available across restarts. It looks for a persist directory
# in this order: `PERSIST_DIR` env, `data/chroma`, `data/chroma_test`,
# `data/chroma_test2` and initializes a ChromaVectorStore if found.
def _load_persisted_store():
    base = os.path.join(os.path.dirname(__file__), "data")
    candidates = []
    if os.getenv("PERSIST_DIR"):
        candidates.append(os.getenv("PERSIST_DIR"))
    candidates.extend([
        os.path.join(base, "chroma"),
        os.path.join(base, "chroma_test"),
        os.path.join(base, "chroma_test2"),
    ])
    for d in candidates:
        try:
            if not d or not os.path.isdir(d):
                continue
            # quick heuristic: chroma.sqlite3 indicates a persisted DB
            sqlite_path = os.path.join(d, "chroma.sqlite3")
            if not os.path.exists(sqlite_path):
                continue
            from vector_store import ChromaVectorStore
            store = ChromaVectorStore(persist_directory=d)
            app.config["vector_store"] = store
            app.config["vector_store_persistent"] = True
            print(f"Loaded persisted vector store from: {d}")
            return True
        except Exception as e:
            print(f"Failed to load persisted store from {d}: {e}")
    return False


# Attempt to load persisted store now (non-fatal)
_load_persisted_store()

# initialize sqlite DB and seed sample campaigns
try:
    init_db(seed=True)
except Exception as e:
    print("Failed to initialize DB:", e)



@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok", "message": "AI CoE Capstone MVP API"})


@app.route("/api/ingest", methods=["POST"])
def api_ingest():
    # Trigger ingestion script (imports locally to avoid circular startup cost)
    from ingest import ingest_csvs

    data = ingest_csvs()
    return jsonify({"status": "ok", "files_ingested": list(data.keys())})


@app.route("/api/query", methods=["POST"])
def api_query():
    payload = request.get_json(force=True)
    q = payload.get("query")
    if not q:
        return jsonify({"error": "query required"}), 400

    # 1. Retrieval: Find relevant context from the vector store (RAG)
    store = app.config.get("vector_store")
    context_docs = []
    if store:
        # Retrieve top 3 most relevant snippets
        retrieved = store.query(q, k=3)
        if retrieved:
            context_docs = [doc["text"] for doc in retrieved]

    # 2. Augmentation: Construct a detailed prompt for the LLM
    # Add all available data as context for the LLM.
    # For production, you'd be more selective.
    full_context = read_campaign_data(CAMPAIGN_DATA_PATH)
    
    # Create a detailed prompt
    prompt = f"""
User Query: "{q}"

Relevant Context from Unstructured Data:
---
{json.dumps(context_docs, indent=2)}
---

Full Dataset (for additional context):
---
{json.dumps(full_context, indent=2)}
---

Based on all the provided data, please answer the user's query.
"""

    # 3. Generation: Get the answer from the LLM
    response = generate_text(prompt)

    # Check for and handle potential errors from the LLM client
    if isinstance(response, dict) and response.get("error"):
        status_code = response.get("status_code", 500)
        return jsonify({"status": "error", "detail": response}), int(status_code)

    return jsonify({
        "status": "ok",
        "query": q,
        "response": response,
        "retrieved_context": context_docs
    })


@app.route("/api/index", methods=["POST"])
def api_index():
    # Index Model 5 (unstructured_data) - use CSV file which has more data
    import csv
    
    # Try to get existing store first
    store = app.config.get("vector_store")
    if store is None:
        store = create_default_store()
        app.config["vector_store"] = store
    
    # Check if already indexed (ChromaDB persists to disk)
    try:
        if hasattr(store, 'collection'):
            count = store.collection.count()
            if count > 100:  # Already has data
                return jsonify({"status": "ok", "indexed": count, "message": "Already indexed, using existing data"})
    except:
        pass
    
    csv_path = os.path.join(os.path.dirname(__file__), "model5_unstructured_data.csv")
    
    docs = []
    if os.path.exists(csv_path):
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                # Column is 'Associated_Text_Snippet' not 'Text_Snippet'
                text = row.get("Associated_Text_Snippet") or row.get("Text_Snippet") or row.get("text") or ""
                if not text or text.strip() == "":
                    continue
                doc = {"id": row.get("id", str(i)), "text": text}
                # include metadata columns
                for k, v in row.items():
                    if k not in ("id", "text", "Text_Snippet", "Associated_Text_Snippet"):
                        doc[k] = v
                docs.append(doc)
                if len(docs) >= 2000:  # Limit for performance
                    break
    
    if not docs:
        return jsonify({"status": "error", "message": "No documents found to index"}), 400
    
    # Clear existing data and re-index
    try:
        if hasattr(store, 'collection'):
            collection_name = store.collection.name
            store.client.delete_collection(collection_name)
            store.collection = store.client.create_collection(collection_name)
    except:
        pass
    
    store.index_documents(docs)
    app.config["vector_store"] = store
    return jsonify({"status": "ok", "indexed": len(docs)})


@app.route("/api/index/persist", methods=["POST"])
def api_index_persist():
    """Index unstructured data and persist vector DB to disk (Chroma) if available.
    Request JSON: { "persist_directory": "optional/path" }
    """
    payload = request.get_json(silent=True) or {}
    persist_dir = payload.get("persist_directory")
    if not persist_dir:
        base = os.path.join(os.path.dirname(__file__), "data")
        persist_dir = os.path.join(base, "chroma")
    os.makedirs(persist_dir, exist_ok=True)
    data = read_campaign_data(CAMPAIGN_DATA_PATH)
    unstruct = data.get("model5_unstructured_data") or data.get("model5_unstructured_data.csv") or data.get("unstructured_data") or []
    if not unstruct:
        return jsonify({"status": "error", "message": "No unstructured_data found in data/campaign_data.json"}), 400
    docs = []
    for i, row in enumerate(unstruct):
        text = row.get("Associated_Text_Snippet") or row.get("text") or row.get("Associated_Text") or ""
        if not text:
            continue
        doc = {"id": row.get("Context_ID", row.get("id", i)), "text": text}
        for k, v in row.items():
            if k not in ("Associated_Text_Snippet", "text"):
                doc[k] = v
        docs.append(doc)
    # create a Chroma-backed store explicitly with persistence
    try:
        from vector_store import ChromaVectorStore
        store = ChromaVectorStore(persist_directory=persist_dir)
    except Exception as e:
        return jsonify({"status": "error", "message": "Failed to initialize Chroma: %s" % str(e), "hint": "If you have a legacy chroma.sqlite3, consider running the chroma-migrate tool on the persistence folder or install chromadb compatible with duckdb+parquet."}), 500
    store.index_documents(docs)
    app.config["vector_store"] = store
    app.config["vector_store_persistent"] = True
    return jsonify({"status": "ok", "indexed": len(docs), "persist_directory": persist_dir})


@app.route("/api/stats", methods=["GET"])
def api_stats():
    """Return basic cleaned data statistics for each ingested model."""
    data = read_campaign_data(CAMPAIGN_DATA_PATH)
    stats = {}
    for k, rows in data.items():
        n = len(rows)
        # compute missingness for top-level keys
        if n == 0:
            stats[k] = {"rows": 0}
            continue
        sample = rows[: min(1000, n)]
        # aggregate null counts per column
        keys = set()
        for r in sample:
            keys.update(r.keys())
        col_missing = {}
        for col in keys:
            missing = sum(1 for r in sample if (r.get(col) is None or r.get(col) == ""))
            col_missing[col] = {"missing_in_sample": missing, "pct_missing": missing / len(sample)}
        stats[k] = {"rows": n, "sample_rows": len(sample), "columns": list(keys), "missing": col_missing}
    return jsonify({"status": "ok", "stats": stats})





@app.route("/api/search", methods=["POST"])
def api_search():
    payload = request.get_json(force=True)
    q = payload.get("query")
    k = int(payload.get("k", 5))
    store = app.config.get("vector_store")
    if store is None:
        return jsonify({"status": "error", "message": "Vector store not initialized. Call /api/index first."}), 400
    res = store.query(q, k=k)
    return jsonify({"status": "ok", "result": res})


@app.route('/api/campaigns', methods=['GET'])
def api_campaigns_list():
    # optional limit param
    try:
        limit = int(request.args.get('limit', 100))
    except Exception:
        limit = 100
    items = get_campaigns(limit=limit)
    return jsonify({"status": "ok", "campaigns": items})


@app.route('/api/campaigns/<int:cid>', methods=['GET'])
def api_campaign_get(cid):
    item = get_campaign(cid)
    if not item:
        return jsonify({"error": "not found"}), 404
    return jsonify({"status": "ok", "campaign": item})


def _require_auth(req):
    auth = req.headers.get('Authorization') or req.args.get('token')
    if not auth:
        return False, None
    if auth.lower().startswith('bearer '):
        token = auth.split(None, 1)[1]
    else:
        token = auth
    ok, user = _verify_token(token)
    return ok, user


@app.route('/api/campaigns', methods=['POST'])
def api_campaign_create():
    ok, user = _require_auth(request)
    if not ok:
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    if not data.get('name'):
        return jsonify({"error": "name required"}), 400
    item = create_campaign(data)
    return jsonify({"status": "ok", "campaign": item}), 201


@app.route('/api/campaigns/<int:cid>', methods=['PUT'])
def api_campaign_update(cid):
    ok, user = _require_auth(request)
    if not ok:
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    item = update_campaign(cid, data)
    if not item:
        return jsonify({"error": "not found"}), 404
    return jsonify({"status": "ok", "campaign": item})


@app.route('/api/campaigns/<int:cid>', methods=['DELETE'])
def api_campaign_delete(cid):
    ok, user = _require_auth(request)
    if not ok:
        return jsonify({"error": "unauthorized"}), 401
    okdel = delete_campaign(cid)
    if not okdel:
        return jsonify({"error": "not found"}), 404
    return jsonify({"status": "ok"})


# ===== Dashboard & Campaign Analytics APIs =====

@app.route('/api/dashboard/stats', methods=['GET'])
def api_dashboard_stats():
    """Get dashboard statistics"""
    import sqlite3
    from datetime import datetime, timedelta
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Total campaigns
        cursor.execute("SELECT COUNT(*) FROM campaigns_master")
        total_campaigns = cursor.fetchone()[0]
        
        # Active campaigns (start_date <= today <= end_date)
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("""
            SELECT COUNT(*) FROM campaigns_master 
            WHERE start_date <= ? AND end_date >= ?
        """, (today, today))
        active_campaigns = cursor.fetchone()[0]
        
        # Total conversions
        cursor.execute("SELECT COUNT(*), SUM(revenue), SUM(cost) FROM conversions")
        row = cursor.fetchone()
        total_conversions = row[0] or 0
        total_revenue = row[1] or 0.0
        total_cost = row[2] or 0.0
        
        # Success rate (campaigns where value >= target)
        cursor.execute("""
            SELECT COUNT(*) FROM campaigns_master 
            WHERE success_metric_value >= CAST(success_metric_value AS REAL)
        """)
        # Actually we need to parse the target properly - it's a text field in our case
        # For now, let's just count campaigns
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN success_metric_value > 0 THEN 1 ELSE 0 END) as with_value
            FROM campaigns_master
        """)
        row = cursor.fetchone()
        success_rate = (row[1] / row[0] * 100) if row[0] > 0 else 0
        
        # Top 10 campaigns by revenue
        cursor.execute("""
            SELECT 
                c.campaign_id,
                c.campaign_focus_attribute,
                c.channel_type,
                COUNT(conv.order_id) as conversion_count,
                SUM(conv.revenue) as total_revenue,
                SUM(conv.cost) as total_cost
            FROM campaigns_master c
            LEFT JOIN conversions conv ON c.campaign_id = conv.campaign_id
            GROUP BY c.campaign_id, c.campaign_focus_attribute, c.channel_type
            HAVING total_revenue IS NOT NULL
            ORDER BY total_revenue DESC
            LIMIT 10
        """)
        top_campaigns = []
        for row in cursor.fetchall():
            top_campaigns.append({
                "campaign_id": row[0],
                "focus": row[1],
                "channel": row[2],
                "conversions": row[3],
                "revenue": round(row[4], 2),
                "cost": round(row[5], 2),
                "profit": round(row[4] - row[5], 2)
            })
        
        # Revenue by channel
        cursor.execute("""
            SELECT 
                c.channel_type,
                COUNT(conv.order_id) as conversions,
                SUM(conv.revenue) as revenue
            FROM campaigns_master c
            LEFT JOIN conversions conv ON c.campaign_id = conv.campaign_id
            GROUP BY c.channel_type
            ORDER BY revenue DESC
        """)
        revenue_by_channel = []
        for row in cursor.fetchall():
            if row[2]:  # Has revenue
                revenue_by_channel.append({
                    "channel": row[0],
                    "conversions": row[1],
                    "revenue": round(row[2], 2)
                })
        
        conn.close()
        
        return jsonify({
            "status": "ok",
            "data": {
                "total_campaigns": total_campaigns,
                "active_campaigns": active_campaigns,
                "total_conversions": total_conversions,
                "total_revenue": round(total_revenue, 2),
                "total_cost": round(total_cost, 2),
                "total_profit": round(total_revenue - total_cost, 2),
                "success_rate": round(success_rate, 1),
                "top_campaigns": top_campaigns,
                "revenue_by_channel": revenue_by_channel
            }
        })
        
    except Exception as e:
        conn.close()
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/campaigns_master', methods=['GET'])
def api_campaigns_master_list():
    """Get list of all campaigns from campaigns_master table"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT campaign_id, experiment_id, test_variant_id, success_metric_target,
               success_metric_value, campaign_focus_attribute, channel_type,
               start_date, end_date
        FROM campaigns_master
        ORDER BY campaign_id
    """)
    
    campaigns = []
    for row in cursor.fetchall():
        campaigns.append({
            "campaign_id": row[0],
            "experiment_id": row[1],
            "test_variant_id": row[2],
            "success_metric_target": row[3],
            "success_metric_value": row[4],
            "campaign_focus_attribute": row[5],
            "channel_type": row[6],
            "start_date": row[7],
            "end_date": row[8]
        })
    
    conn.close()
    return jsonify({"status": "ok", "campaigns": campaigns})


@app.route('/api/campaigns_master/<campaign_id>', methods=['GET'])
def api_campaign_master_detail(campaign_id):
    """Get campaign details with associated conversions"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get campaign details
    cursor.execute("""
        SELECT campaign_id, experiment_id, test_variant_id, success_metric_target,
               success_metric_value, campaign_focus_attribute, channel_type,
               start_date, end_date
        FROM campaigns_master
        WHERE campaign_id = ?
    """, (campaign_id,))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "error", "message": "Campaign not found"}), 404
    
    campaign = {
        "campaign_id": row[0],
        "experiment_id": row[1],
        "test_variant_id": row[2],
        "success_metric_target": row[3],
        "success_metric_value": row[4],
        "campaign_focus_attribute": row[5],
        "channel_type": row[6],
        "start_date": row[7],
        "end_date": row[8]
    }
    
    # Get conversion statistics
    cursor.execute("""
        SELECT 
            COUNT(*) as conversion_count,
            SUM(revenue) as total_revenue,
            SUM(cost) as total_cost,
            AVG(revenue) as avg_revenue,
            COUNT(DISTINCT customer_id) as unique_customers
        FROM conversions
        WHERE campaign_id = ?
    """, (campaign_id,))
    
    stats_row = cursor.fetchone()
    campaign["stats"] = {
        "conversion_count": stats_row[0] or 0,
        "total_revenue": round(stats_row[1] or 0, 2),
        "total_cost": round(stats_row[2] or 0, 2),
        "profit": round((stats_row[1] or 0) - (stats_row[2] or 0), 2),
        "avg_revenue": round(stats_row[3] or 0, 2),
        "unique_customers": stats_row[4] or 0
    }
    
    # Get top conversions by revenue (limit to 1000 for performance)
    limit = int(request.args.get('limit', 10))
    limit = min(limit, 1000)  # Cap at 1000
    
    cursor.execute("""
        SELECT order_id, date, customer_id, test_variant_id, revenue, cost, purchase_channel, geo_target_id
        FROM conversions
        WHERE campaign_id = ?
        ORDER BY revenue DESC
        LIMIT ?
    """, (campaign_id, limit))
    
    conversions = []
    for row in cursor.fetchall():
        conversions.append({
            "order_id": row[0],
            "date": row[1],
            "customer_id": row[2],
            "test_variant_id": row[3],
            "revenue": round(row[4], 2),
            "cost": round(row[5], 2),
            "purchase_channel": row[6],
            "geo_target_id": row[7]
        })
    
    campaign["recent_conversions"] = conversions
    
    conn.close()
    return jsonify({"status": "ok", "campaign": campaign})


@app.route("/api/campaigns_master/<campaign_id>/generate_report", methods=["POST"])
def generate_campaign_report(campaign_id):
    """Generate AI-powered campaign analysis report"""
    try:
        payload = request.get_json(force=True)
        tone = payload.get("tone", "executive")  # executive or deep-dive
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get campaign data (Model 1)
        cursor.execute("SELECT * FROM campaigns_master WHERE campaign_id = ?", (campaign_id,))
        campaign_row = cursor.fetchone()
        if not campaign_row:
            conn.close()
            return jsonify({"error": "Campaign not found"}), 404
        
        campaign_data = {
            "campaign_id": campaign_row[0],
            "experiment_id": campaign_row[1],
            "start_date": campaign_row[2],
            "end_date": campaign_row[3],
            "success_metric_target": campaign_row[4],
            "success_metric_value": campaign_row[5],
            "campaign_focus_attribute": campaign_row[6],
            "channel_type": campaign_row[7]
        }
        
        # Get conversion stats (Model 2)
        cursor.execute("""
            SELECT 
                COUNT(*) as conversion_count,
                SUM(revenue) as total_revenue,
                SUM(cost) as total_cost,
                AVG(revenue) as avg_revenue,
                COUNT(DISTINCT customer_id) as unique_customers
            FROM conversions WHERE campaign_id = ?
        """, (campaign_id,))
        stats = cursor.fetchone()
        
        # Get customer insights (Model 3)
        cursor.execute("""
            SELECT 
                c.income_group,
                c.age_group,
                c.geo_location_cluster,
                AVG(c.ltv_score) as avg_ltv,
                COUNT(DISTINCT c.customer_id) as customer_count
            FROM customers c
            INNER JOIN conversions conv ON c.customer_id = conv.customer_id
            WHERE conv.campaign_id = ?
            GROUP BY c.income_group, c.age_group, c.geo_location_cluster
            ORDER BY customer_count DESC
            LIMIT 10
        """, (campaign_id,))
        customer_segments = cursor.fetchall()
        
        # Get product performance (Model 4)
        cursor.execute("""
            SELECT 
                t.l2_category,
                t.l3_subcategory,
                COUNT(*) as transaction_count,
                SUM(t.net_amount) as total_revenue,
                AVG(t.net_amount) as avg_transaction
            FROM transactions t
            INNER JOIN conversions conv ON t.order_id = conv.order_id
            WHERE conv.campaign_id = ?
            GROUP BY t.l2_category, t.l3_subcategory
            ORDER BY total_revenue DESC
            LIMIT 10
        """, (campaign_id,))
        product_performance = cursor.fetchall()
        
        conn.close()
        
        # Query vector store (Model 5)
        vector_insights = []
        try:
            store = app.config.get("vector_store")
            if store and hasattr(store, 'collection'):
                # Search by campaign_id
                results = store.collection.query(
                    query_texts=[f"campaign {campaign_id} feedback complaints issues"],
                    n_results=5,
                    where={"campaign_id": campaign_id}
                )
                if results and results.get('documents'):
                    vector_insights = results['documents'][0]
        except Exception as e:
            print(f"Vector search warning: {e}")
        
        # Build context for LLM
        context = f"""
Campaign Analysis Data:

CAMPAIGN OVERVIEW (Model 1):
- Campaign ID: {campaign_data['campaign_id']}
- Focus: {campaign_data['campaign_focus_attribute']}
- Channel: {campaign_data['channel_type']}
- Period: {campaign_data['start_date']} to {campaign_data['end_date']}
- Target Metric: {campaign_data['success_metric_target']} = {campaign_data['success_metric_value']}

PERFORMANCE METRICS (Model 2):
- Total Conversions: {stats[0]:,}
- Total Revenue: ${stats[1]:,.2f}
- Total Cost: ${stats[2]:,.2f}
- Profit: ${(stats[1] - stats[2]):,.2f}
- Average Revenue per Conversion: ${stats[3]:,.2f}
- Unique Customers: {stats[4]:,}
- ROI: {((stats[1] - stats[2]) / stats[2] * 100):.1f}%

CUSTOMER INSIGHTS (Model 3):
Top Customer Segments:
"""
        for seg in customer_segments[:5]:
            context += f"- {seg[1]} {seg[0]} in {seg[2]}: {seg[4]} customers, Avg LTV: {seg[3]:.1f}\n"
        
        context += "\nPRODUCT PERFORMANCE (Model 4):\nTop Products:\n"
        for prod in product_performance[:5]:
            context += f"- {prod[0]} > {prod[1]}: {prod[2]} transactions, ${prod[3]:,.0f} revenue\n"
        
        if vector_insights:
            context += f"\nCUSTOMER FEEDBACK (Model 5):\n{chr(10).join(vector_insights[:3])}\n"
        
        # Generate report based on tone
        if tone == "executive":
            prompt = f"""You are a marketing executive preparing a concise strategic summary for leadership.

{context}

Write a 3-4 paragraph executive summary that includes:
1. Key performance highlights (ROI, conversions, revenue)
2. Strategic insights about customer segments and product performance
3. Top 2-3 actionable recommendations for optimization

Use business language, focus on outcomes, and be concise."""
        else:  # deep-dive
            prompt = f"""You are a data analyst preparing a comprehensive technical analysis.

{context}

Write a detailed 6-8 section analysis that includes:
1. Campaign Performance Breakdown
2. Statistical Analysis (conversion rates, ROI calculations)
3. Customer Segmentation Insights
4. Product Category Performance
5. Channel Effectiveness
6. Customer Feedback Summary (if available)
7. Methodology Notes
8. Detailed Recommendations with supporting data

Use technical language, include specific numbers, and explain analytical methodology."""
        
        # Call LLM
        report_result = generate_text(prompt)
        
        if isinstance(report_result, dict) and report_result.get("error"):
            return jsonify({"error": "LLM generation failed", "detail": report_result}), 500
        
        # Extract text from LLM response
        if isinstance(report_result, dict) and "text" in report_result:
            report_text = report_result["text"]
        elif isinstance(report_result, str):
            report_text = report_result
        else:
            report_text = str(report_result)
        
        return jsonify({
            "status": "ok",
            "report": report_text,
            "tone": tone,
            "campaign_id": campaign_id
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/llm", methods=["POST"])
def api_llm():
    """Data-aware AI assistant - simplified for speed"""
    payload = request.get_json(force=True)
    user_prompt = payload.get("prompt")
    if not user_prompt:
        return jsonify({"error": "prompt required"}), 400
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Quick overall stats
        cursor.execute("""
            SELECT COUNT(*) as conversions, SUM(revenue) as revenue, 
                   SUM(cost) as cost, COUNT(DISTINCT customer_id) as customers
            FROM conversions
        """)
        stats = cursor.fetchone()
        
        # Check if user is asking about a specific campaign
        import re
        campaign_ids = re.findall(r'\b[A-Z]{3}\d{4}\b', user_prompt.upper())
        
        specific_campaign_data = []
        if campaign_ids:
            # Query specific campaigns mentioned in prompt
            placeholders = ','.join(['?' for _ in campaign_ids])
            cursor.execute(f"""
                SELECT c.campaign_id, cm.channel_type, cm.start_date, cm.end_date,
                       COUNT(*) as conversions, SUM(c.revenue) as revenue, 
                       SUM(c.cost) as cost, AVG(c.revenue) as avg_revenue
                FROM conversions c
                JOIN campaigns_master cm ON c.campaign_id = cm.campaign_id
                WHERE c.campaign_id IN ({placeholders})
                GROUP BY c.campaign_id
            """, campaign_ids)
            
            for r in cursor.fetchall():
                specific_campaign_data.append({
                    "id": r[0], "channel": r[1], "start": r[2], "end": r[3],
                    "conversions": r[4], "revenue": round(r[5],2), 
                    "cost": round(r[6],2), "profit": round(r[5]-r[6],2),
                    "roi": round((r[5]-r[6])/r[6]*100,1) if r[6]>0 else 0,
                    "avg_revenue": round(r[7],2)
                })
        
        # All campaigns (for context)
        cursor.execute("""
            SELECT c.campaign_id, cm.channel_type, COUNT(*) as conversions, 
                   SUM(c.revenue) as revenue, SUM(c.cost) as cost
            FROM conversions c
            JOIN campaigns_master cm ON c.campaign_id = cm.campaign_id
            GROUP BY c.campaign_id
            ORDER BY revenue DESC
        """)
        all_campaigns = [{"id": r[0], "channel": r[1], "conversions": r[2], 
                          "revenue": round(r[3],2), "cost": round(r[4],2), 
                          "roi": round((r[3]-r[4])/r[4]*100,1) if r[4]>0 else 0} 
                         for r in cursor.fetchall()]
        
        # Channel performance
        cursor.execute("""
            SELECT purchase_channel, COUNT(*), SUM(revenue), AVG(revenue)
            FROM conversions
            GROUP BY purchase_channel
            ORDER BY SUM(revenue) DESC
        """)
        channels = [{"channel": r[0], "conversions": r[1], "revenue": round(r[2],2), "avg": round(r[3],2)} 
                    for r in cursor.fetchall()]
        
        conn.close()
        
        # Build concise context
        specific_section = ""
        if specific_campaign_data:
            specific_section = f"\nSPECIFIC CAMPAIGN(S) REQUESTED:\n{json.dumps(specific_campaign_data, indent=2)}\n"
        
        context = f"""You are a data analyst. Answer using this data:

    OVERALL PERFORMANCE:
    - Conversions: {stats[0]:,}
    - Revenue: ${stats[1]:,.0f}
    - Cost: ${stats[2]:,.0f}
    - Profit: ${(stats[1]-stats[2]):,.0f}
    - Customers: {stats[3]:,}
    {specific_section}
    ALL CAMPAIGNS (for context):
    {json.dumps(all_campaigns, indent=2)}

    CHANNEL PERFORMANCE:
    {json.dumps(channels, indent=2)}

    USER QUESTION: {user_prompt}

    Provide response in TWO sections:

    **DATA INSIGHTS:**
    Factual analysis with specific numbers from the data above.

    **RECOMMENDATIONS & NEXT STEPS:**
    3-5 actionable recommendations based on the data.

    Keep total response under 400 words."""

        # Call LLM
        llm_response = generate_text(context, max_output_tokens=1024)
        
        if isinstance(llm_response, dict) and llm_response.get("error"):
            return jsonify({"status": "error", "detail": llm_response}), 500
        
        if isinstance(llm_response, dict) and "text" in llm_response:
            response_text = llm_response["text"]
        else:
            response_text = str(llm_response)
        
        return jsonify({"status": "ok", "response": {"text": response_text}})
        
    except Exception as e:
        print(f"Error in api_llm: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/login", methods=["POST"])
def api_login():
    """Very small demo login endpoint. Reads `AUTH_USER`/`AUTH_PASS` from env.
    Returns a short-lived token on success.
    """
    payload = request.get_json(silent=True) or {}
    username = payload.get("username")
    password = payload.get("password")
    # fallback defaults for local demo
    expected_user = os.getenv("AUTH_USER", "admin")
    expected_pass = os.getenv("AUTH_PASS", "password")
    if username != expected_user or password != expected_pass:
        return jsonify({"status": "error", "message": "invalid credentials"}), 401

    # generate a token and store with expiry (1 hour)
    token = secrets.token_urlsafe(32)
    expiry = int(time.time()) + 3600
    app.config["auth_tokens"][token] = expiry
    return jsonify({"status": "ok", "token": token, "expires_at": expiry})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    payload = request.get_json(silent=True) or {}
    token = payload.get("token")
    if not token:
        return jsonify({"status": "error", "message": "token required"}), 400
    app.config.get("auth_tokens", {}).pop(token, None)
    return jsonify({"status": "ok"})


# ===== Analytics APIs (Phase 2) =====

@app.route('/api/analytics/customers', methods=['GET'])
def api_analytics_customers():
    """Customer analytics - only customers linked to campaigns"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Customer segments breakdown
    cursor.execute('''
        SELECT 
            c.income_group,
            c.age_group,
            COUNT(DISTINCT c.customer_id) as customer_count,
            COUNT(DISTINCT conv.order_id) as total_orders,
            SUM(conv.revenue) as total_revenue,
            AVG(c.ltv_score) as avg_ltv_score
        FROM customers c
        INNER JOIN conversions conv ON c.customer_id = conv.customer_id
        GROUP BY c.income_group, c.age_group
        ORDER BY total_revenue DESC
    ''')
    segments = []
    for row in cursor.fetchall():
        segments.append({
            'income_group': row[0],
            'age_group': row[1],
            'customer_count': row[2],
            'total_orders': row[3],
            'total_revenue': row[4],
            'avg_ltv_score': row[5]
        })
    
    # Top customers by revenue
    cursor.execute('''
        SELECT 
            c.customer_id,
            c.income_group,
            c.age_group,
            c.geo_location_cluster,
            c.ltv_score,
            COUNT(DISTINCT conv.order_id) as order_count,
            SUM(conv.revenue) as total_revenue,
            SUM(conv.cost) as total_cost,
            SUM(conv.revenue - conv.cost) as total_profit
        FROM customers c
        INNER JOIN conversions conv ON c.customer_id = conv.customer_id
        GROUP BY c.customer_id
        ORDER BY total_revenue DESC
        LIMIT 50
    ''')
    top_customers = []
    for row in cursor.fetchall():
        top_customers.append({
            'customer_id': row[0],
            'income_group': row[1],
            'age_group': row[2],
            'geo_location': row[3],
            'ltv_score': row[4],
            'order_count': row[5],
            'total_revenue': row[6],
            'total_cost': row[7],
            'total_profit': row[8]
        })
    
    # Demographics distribution
    cursor.execute('''
        SELECT 
            c.age_group,
            COUNT(DISTINCT c.customer_id) as count
        FROM customers c
        INNER JOIN conversions conv ON c.customer_id = conv.customer_id
        GROUP BY c.age_group
        ORDER BY count DESC
    ''')
    age_distribution = [{'age_group': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    cursor.execute('''
        SELECT 
            c.income_group,
            COUNT(DISTINCT c.customer_id) as count
        FROM customers c
        INNER JOIN conversions conv ON c.customer_id = conv.customer_id
        GROUP BY c.income_group
        ORDER BY count DESC
    ''')
    income_distribution = [{'income_group': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    cursor.execute('''
        SELECT 
            c.geo_location_cluster,
            COUNT(DISTINCT c.customer_id) as count
        FROM customers c
        INNER JOIN conversions conv ON c.customer_id = conv.customer_id
        GROUP BY c.geo_location_cluster
        ORDER BY count DESC
    ''')
    geo_distribution = [{'geo_location': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    conn.close()
    
    return jsonify({
        'data': {
            'segments': segments,
            'top_customers': top_customers,
            'demographics': {
                'age_distribution': age_distribution,
                'income_distribution': income_distribution,
                'geo_distribution': geo_distribution
            }
        }
    })


@app.route('/api/analytics/products', methods=['GET'])
def api_analytics_products():
    """Product performance analytics - only products from campaign-linked transactions"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Top products by revenue
    cursor.execute('''
        SELECT 
            t.l4_product,
            t.l2_category,
            t.l1_sector,
            COUNT(DISTINCT t.order_id) as order_count,
            SUM(t.unit_purchased) as total_units,
            SUM(t.total_amount) as total_revenue,
            SUM(t.net_amount) as net_revenue,
            AVG(t.total_amount) as avg_order_value
        FROM transactions t
        INNER JOIN conversions conv ON t.order_id = conv.order_id
        GROUP BY t.l4_product, t.l2_category, t.l1_sector
        ORDER BY total_revenue DESC
        LIMIT 50
    ''')
    top_products = []
    for row in cursor.fetchall():
        top_products.append({
            'product': row[0],
            'category': row[1],
            'sector': row[2],
            'order_count': row[3],
            'total_units': row[4],
            'total_revenue': row[5],
            'net_revenue': row[6],
            'avg_order_value': row[7]
        })
    
    # Product category performance
    cursor.execute('''
        SELECT 
            t.l2_category,
            COUNT(DISTINCT t.order_id) as order_count,
            SUM(t.unit_purchased) as total_units,
            SUM(t.total_amount) as total_revenue,
            AVG(t.total_amount) as avg_order_value
        FROM transactions t
        INNER JOIN conversions conv ON t.order_id = conv.order_id
        GROUP BY t.l2_category
        ORDER BY total_revenue DESC
    ''')
    category_performance = []
    for row in cursor.fetchall():
        category_performance.append({
            'category': row[0],
            'order_count': row[1],
            'total_units': row[2],
            'total_revenue': row[3],
            'avg_order_value': row[4]
        })
    
    # Transaction volume trends (by sector)
    cursor.execute('''
        SELECT 
            t.l1_sector,
            COUNT(DISTINCT t.order_id) as transaction_count,
            SUM(t.total_amount) as total_revenue
        FROM transactions t
        INNER JOIN conversions conv ON t.order_id = conv.order_id
        GROUP BY t.l1_sector
        ORDER BY transaction_count DESC
    ''')
    sector_trends = []
    for row in cursor.fetchall():
        sector_trends.append({
            'sector': row[0],
            'transaction_count': row[1],
            'total_revenue': row[2]
        })
    
    # Average transaction value
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT t.order_id) as total_transactions,
            AVG(t.total_amount) as avg_transaction_value,
            SUM(t.total_amount) as total_revenue,
            AVG(t.discount_amount) as avg_discount,
            AVG(t.shipping_fee) as avg_shipping
        FROM transactions t
        INNER JOIN conversions conv ON t.order_id = conv.order_id
    ''')
    row = cursor.fetchone()
    transaction_summary = {
        'total_transactions': row[0],
        'avg_transaction_value': row[1],
        'total_revenue': row[2],
        'avg_discount': row[3],
        'avg_shipping': row[4]
    }
    
    conn.close()
    
    return jsonify({
        'data': {
            'top_products': top_products,
            'category_performance': category_performance,
            'sector_trends': sector_trends,
            'transaction_summary': transaction_summary
        }
    })


if __name__ == "__main__":
    # Auto-load vector store on startup if it exists
    print("Initializing vector store...")
    try:
        store = create_default_store()
        if hasattr(store, 'collection'):
            count = store.collection.count()
            if count > 0:
                app.config["vector_store"] = store
                print(f"✓ Loaded existing vector store with {count} documents")
            else:
                print("✗ Vector store is empty. Use /api/index to populate it.")
        else:
            print("✗ Vector store not available. Use /api/index to populate it.")
    except Exception as e:
        print(f"⚠ Vector store initialization: {e}")
    
    app.run(host="127.0.0.1", port=5001, debug=True)
