import os
from fastapi import FastAPI, Query, HTTPException, status
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager

# Import database, pipeline and scheduler modules
from src.database import init_db, query_articles, get_stats
from src.scheduler import start_scheduler, shutdown_scheduler, trigger_immediate_fetch

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles FastAPI startup and shutdown lifecycle events.
    Initializes the SQLite database and starts the background news-fetching scheduler.
    """
    # Startup logic
    print("Starting FinNews Intelligence Application...")
    init_db()
    # Start scheduler to fetch and process news periodically (runs every 15 mins by default)
    start_scheduler(interval_minutes=15)
    
    yield
    
    # Shutdown logic
    print("Shutting down FinNews Intelligence Application...")
    shutdown_scheduler()

app = FastAPI(
    title="FinNews Intelligence API",
    description="API that filters, enriches, and stores financial news with ML metadata in SQLite.",
    version="2.0.0",
    lifespan=lifespan
)

@app.get("/", response_class=HTMLResponse)
def read_root():
    """Serves the beautifully designed simple testing HTML dashboard."""
    template_path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
    if not os.path.exists(template_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Dashboard index.html template not found."
        )
    
    with open(template_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/news/financial")
def get_financial_news(
    query: str = Query(default=None, description="Search keyword in title, description, or content"),
    min_impact: float = Query(default=0.0, ge=0.0, le=1.0, description="Minimum impact score (0.0 to 1.0)"),
    sector: str = Query(default=None, description="Filter by market sector (e.g. energy, tech, defense, forex, commodities)"),
    limit: int = Query(default=50, ge=1, le=100, description="Maximum number of articles to return"),
    offset: int = Query(default=0, ge=0, description="Offset for pagination")
):
    """
    Retrieves enriched financial news articles cached in SQLite.
    Performs lightning-fast DB queries with full-text search, sector filtering, and impact thresholding.
    """
    articles = query_articles(
        query_str=query, 
        sector=sector, 
        min_impact=min_impact, 
        limit=limit, 
        offset=offset
    )
    return {"count": len(articles), "articles": articles}

@app.post("/news/fetch-now")
def trigger_ingest_now(query: str = Query(default=None, description="Custom query to fetch from NewsAPI")):
    """
    Triggers an immediate background task to fetch latest news,
    process it via BERT/spacy, and ingest new articles into SQLite.
    """
    started = trigger_immediate_fetch(query=query)
    if started:
        return {"status": "success", "message": "News fetch and enrichment process triggered in background."}
    else:
        return {"status": "busy", "message": "A fetch and enrichment job is already running."}

@app.get("/news/stats")
def get_cache_statistics():
    """
    Returns high-level statistics and aggregate figures on the news cached in the database.
    Useful for populating visual analytical dashboards.
    """
    stats = get_stats()
    return stats
