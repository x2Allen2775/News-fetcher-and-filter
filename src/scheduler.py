import logging
import threading
from apscheduler.schedulers.background import BackgroundScheduler
from src.news_fetcher import fetch_raw_news
from src.ml_pipeline import get_sentiment, tag_sectors, extract_entities, compute_impact_score
from src.database import save_article, article_exists

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler")

# Create a global background scheduler instance
scheduler = BackgroundScheduler()

# Lock to prevent concurrent ingestion runs
_fetch_lock = threading.Lock()

def fetch_and_enrich_news_job(query="economy OR stocks OR trade", page_size=20):
    """
    Background job that fetches articles from NewsAPI, filters out duplicates
    already stored in SQLite, runs the ML enrichment pipeline, and caches the results.
    """
    if not _fetch_lock.acquire(blocking=False):
        logger.info("Ingestion job is already running, skipping this trigger.")
        return
        
    try:
        logger.info(f"Ingesting latest articles for query: '{query}'...")
        raw_articles = fetch_raw_news(query=query, page_size=page_size)
        
        if not raw_articles:
            logger.info("No articles returned from NewsAPI (or key not configured).")
            return
            
        new_count = 0
        duplicate_count = 0
        
        for article in raw_articles:
            url = article.get("url")
            if not url:
                continue
                
            # Skip if already cached
            if article_exists(url):
                duplicate_count += 1
                continue
                
            title = article.get("title") or ""
            desc = article.get("description") or ""
            content = article.get("content") or ""
            text = f"{title}. {desc}"
            
            # Skip brief placeholder articles
            if len(text.strip()) < 5:
                continue
                
            # Perform ML Enrichment
            sentiment = get_sentiment(text)
            sectors = tag_sectors(text)
            entities = extract_entities(text)
            impact = compute_impact_score(sentiment, sectors, entities)
            
            # Save enriched article
            saved = save_article({
                "title": title,
                "description": desc,
                "content": content,
                "source": article.get("source", {}).get("name", "Unknown"),
                "published_at": article.get("publishedAt"),
                "url": url,
                "sentiment_label": sentiment["label"],
                "sentiment_score": sentiment["score"],
                "sectors": sectors,
                "entities": entities,
                "impact_score": impact
            })
            
            if saved:
                new_count += 1
                
        logger.info(f"Ingestion completed. Processed {new_count} new articles. Ignored {duplicate_count} duplicates.")
    except Exception as e:
        logger.error(f"Error in news ingestion job: {e}")
    finally:
        _fetch_lock.release()

def start_scheduler(interval_minutes=15):
    """Starts the background scheduler and adds the news ingestion job."""
    if not scheduler.running:
        scheduler.add_job(
            fetch_and_enrich_news_job,
            "interval",
            minutes=interval_minutes,
            id="financial_news_job",
            replace_existing=True
        )
        scheduler.start()
        logger.info(f"Background scheduler started. Ingest job runs every {interval_minutes} minutes.")
        
        # Trigger an initial fetch asynchronously in a thread so server startup isn't blocked
        threading.Thread(target=fetch_and_enrich_news_job, kwargs={"page_size": 25}, daemon=True).start()

def shutdown_scheduler():
    """Gracefully shuts down the background scheduler."""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Background scheduler shut down successfully.")

def trigger_immediate_fetch(query: str = None) -> bool:
    """Triggers an immediate ingestion run in a background thread."""
    if _fetch_lock.locked():
        return False
        
    kwargs = {"page_size": 25}
    if query:
        kwargs["query"] = query
    threading.Thread(target=fetch_and_enrich_news_job, kwargs=kwargs, daemon=True).start()
    return True
