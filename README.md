# FinNews Intelligence Pipeline & API

A high-performance financial news ingestion and enrichment pipeline. It periodically fetches live news from [NewsAPI](https://newsapi.org/), runs heavy NLP models in the background (FinBERT for sentiment and market impact scoring, and spaCy for named entity recognition), caches the enriched metadata into a SQLite database, and exposes a blazing fast FastAPI interface (sub-2ms response times) along with a glassmorphic dashboard UI.

---

## 🚀 Key Features

* **High-Speed SQLite Caching**: Eliminates on-the-fly machine learning model inference delays (which take 5-10 seconds per request) by querying pre-computed metadata in under 2 milliseconds.
* **Background Scheduler**: Powered by `APScheduler` to run a thread-locked news ingestion, FinBERT sentiment scoring, and entity extraction pipeline every 15 minutes.
* **FinBERT Sentiment & Impact Scoring**: Evaluates raw financial texts using `ProsusAI/finbert` to extract positive/neutral/negative confidence scores and heuristic market impact scores.
* **spaCy Entity Extraction**: Automatically extracts and groups named entities like Organizations, Countries, and Persons to form interactive tag clouds.
* **FastAPI Server**: Robust API endpoints with modern ASGI performance, interactive `/docs` (Swagger UI), and lifespan management.
* **Premium Dashboard**: A single-file, beautifully responsive dark-mode glassmorphic testing dashboard built with Vanilla HTML, CSS, and JS. It lets you query keywords, filter by sector tags, slide minimum impact thresholds, and view expanding NLP details immediately.

---

## 🛠️ Architecture Design

```mermaid
graph TD
    A[NewsAPI /v2/everything] -->|Ingestion Layer| B[APScheduler / Every 15 mins]
    B -->|Fetch raw articles| C[ML Pipeline - FinBERT & spaCy]
    C -->|Run Sentiment & Entity Extraction| D[SQLite Database - news_cache.db]
    D -->|Persistent Fast Storage| E[FastAPI Backend - main.py]
    E -->|Route: /news/financial| F[External Projects / Integration API]
    E -->|Route: /| G[Glassmorphic Web Dashboard]
```

---

## 📂 Project Structure

```text
news-filter-api/
├── src/
│   ├── database.py       # SQLite schema, indexing, and analytics queries
│   ├── main.py           # FastAPI server, lifespan setup, endpoints
│   ├── ml_pipeline.py    # FinBERT sentiment analysis & spaCy NER extraction
│   ├── news_fetcher.py   # Raw article ingestion from NewsAPI
│   ├── scheduler.py      # Background APScheduler configuration & lock management
│   └── templates/
│       └── index.html    # Glassmorphic dark-mode web testing dashboard
├── .gitignore            # Excludes env, DB, dependencies, and temporary files
├── requirements.txt      # Project Python dependencies
└── README.md             # Project documentation (this file)
```

---

## ⚙️ Local Setup Instructions

### 1. Clone & Set Up a Virtual Environment

```bash
# Clone the repository
git clone https://github.com/x2Allen2775/News-fetcher-and-filter.git
cd News-fetcher-and-filter

# Create virtual environment
python3 -m venv venv

# Activate virtual environment (Mac/Linux)
source venv/bin/activate
```

### 2. Install Dependencies

```bash
# Install core Python libraries
pip install -r requirements.txt

# Download the spaCy English language model
python -m spacy download en_core_web_sm
```

### 3. Environment Variables Configuration

Create a file named `.env` in the root directory and add your NewsAPI key:

```env
NEWSAPI_KEY=YOUR_NEWSAPI_KEY_HERE
```

---

## 🏃 Running the Application

To boot up the FastAPI application with reloading enabled:

```bash
uvicorn src.main:app --reload
```

When the server starts:
1. It initializes the SQLite database schema inside `news_cache.db` if it doesn't already exist.
2. It starts the background scheduler and immediately triggers an initial boot-fetch to pre-seed your database with enriched financial articles.
3. The server becomes available at: **`http://127.0.0.1:8000/`**

---

## 🔌 API Calibration & Integration

To calibrate this intelligence stream with external python projects or web UIs, query the exposed FastAPI endpoints.

### 🐍 Python Integration

Use the `requests` library to fetch filtered financial news instantly:

```python
import requests

def fetch_market_shocks(keyword=None, sector=None, min_impact=0.0):
    url = "http://127.0.0.1:8000/news/financial"
    params = {
        "min_impact": min_impact
    }
    if keyword:
        params["query"] = keyword
    if sector:
        params["sector"] = sector # Supported sectors: tech, energy, defense, forex, commodities
        
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        print(f"Loaded {data['count']} cached articles in milliseconds.")
        for article in data["articles"]:
            title = article["title"]
            source = article["source"]
            impact = article["ml_metadata"]["impact_score"]
            sentiment = article["ml_metadata"]["sentiment"]["label"]
            entities = article["ml_metadata"]["entities"]
            
            print(f"\n📰 [{source}] (Impact: {impact}) - {title}")
            print(f"   Sentiment: {sentiment}")
            print(f"   Orgs: {entities['orgs']}")
            
        return data["articles"]
    except requests.RequestException as e:
        print(f"Failed to query news intelligence: {e}")
        return []

# Fetch high-impact news related to the 'energy' sector
fetch_market_shocks(sector="energy", min_impact=0.4)
```

### 🌐 Frontend (JavaScript fetch) Integration

Query the cache directly from your browser applications:

```javascript
async function fetchCachedFinancialNews() {
    const params = new URLSearchParams({
        min_impact: 0.35,        // Filter for moderate-to-high impact
        sector: "tech"           // Only return technology-related news
    });

    try {
        const response = await fetch(`http://127.0.0.1:8000/news/financial?${params.toString()}`);
        if (!response.ok) throw new Error("API Offline");
        
        const data = await response.json();
        console.log("Sub-millisecond Enriched News:", data.articles);
    } catch (error) {
        console.error("News fetch failed:", error);
    }
}

fetchCachedFinancialNews();
```

---

## 📡 API Endpoints Summary

| Endpoint | Method | Response Payload | Description |
|---|---|---|---|
| `/` | `GET` | HTML Page | Serves the interactive testing dashboard UI |
| `/news/financial` | `GET` | JSON | Fetches filtered articles from cache. (Fast and performant) |
| `/news/stats` | `GET` | JSON | Returns live aggregate statistics for sentiment distributions and entity clouds |
| `/news/fetch-now` | `POST` | JSON | Triggers the ingestion worker instantly to grab and enrich latest news |
| `/docs` | `GET` | Swagger Documentation | Fully interactive Swagger API testing playground |
