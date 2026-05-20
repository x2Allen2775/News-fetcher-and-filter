import os
import sqlite3
import json
from datetime import datetime

# Resolve the database path to the project root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "news_cache.db")

def get_db_connection():
    """Establishes and returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema if it doesn't already exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            content TEXT,
            source TEXT,
            published_at TEXT,
            url TEXT UNIQUE,
            sentiment_label TEXT,
            sentiment_score REAL,
            sectors TEXT,
            entities TEXT,
            impact_score REAL,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def article_exists(url: str) -> bool:
    """Checks whether an article with the given URL already exists in the database."""
    if not url:
        return False
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def save_article(art: dict) -> bool:
    """Inserts a new enriched article into the database. Returns True if saved, False if ignored."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO articles (
                title, description, content, source, published_at, url,
                sentiment_label, sentiment_score, sectors, entities, impact_score, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            art.get("title"),
            art.get("description"),
            art.get("content"),
            art.get("source"),
            art.get("published_at"),
            art.get("url"),
            art.get("sentiment_label"),
            art.get("sentiment_score"),
            json.dumps(art.get("sectors", [])),
            json.dumps(art.get("entities", {})),
            art.get("impact_score"),
            datetime.utcnow().isoformat()
        ))
        conn.commit()
        # Rowcount is 1 if inserted, 0 if ignored due to INSERT OR IGNORE
        success = cursor.rowcount > 0
        return success
    except sqlite3.Error as e:
        print(f"Database insert error: {e}")
        return False
    finally:
        conn.close()

def query_articles(query_str: str = None, sector: str = None, min_impact: float = 0.0, limit: int = 50, offset: int = 0):
    """
    Queries articles from the database with flexible filters for full-text queries,
    sector tags, and minimum impact scores.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Base query
    sql = "SELECT * FROM articles WHERE impact_score >= ?"
    params = [min_impact]
    
    # Add full-text query filter
    if query_str:
        sql += " AND (title LIKE ? OR description LIKE ? OR content LIKE ?)"
        like_str = f"%{query_str}%"
        params.extend([like_str, like_str, like_str])
        
    # Add sector filter (stored as a JSON list, e.g. ["tech", "energy"])
    if sector:
        sql += " AND sectors LIKE ?"
        params.append(f'%"{sector.lower()}"%')
        
    # Sort by publication date desc
    sql += " ORDER BY published_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    
    articles = []
    for row in rows:
        articles.append({
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "content": row["content"],
            "source": row["source"],
            "published_at": row["published_at"],
            "url": row["url"],
            "ml_metadata": {
                "sentiment": {
                    "label": row["sentiment_label"],
                    "score": row["sentiment_score"]
                },
                "sectors": json.loads(row["sectors"]) if row["sectors"] else [],
                "entities": json.loads(row["entities"]) if row["entities"] else {"people": [], "orgs": [], "countries": []},
                "impact_score": row["impact_score"]
            }
        })
    conn.close()
    return articles

def get_stats():
    """Generates analytics of cached news data for UI dashboards."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total count
    cursor.execute("SELECT COUNT(*) FROM articles")
    total_count = cursor.fetchone()[0]
    
    if total_count == 0:
        conn.close()
        return {
            "total_count": 0,
            "avg_impact": 0.0,
            "sentiment_counts": {"positive": 0, "neutral": 0, "negative": 0},
            "top_entities": {"people": [], "orgs": [], "countries": []}
        }
    
    # Average impact
    cursor.execute("SELECT AVG(impact_score) FROM articles")
    avg_impact = round(cursor.fetchone()[0] or 0.0, 4)
    
    # Sentiment distribution
    cursor.execute("SELECT sentiment_label, COUNT(*) FROM articles GROUP BY sentiment_label")
    sentiment_rows = cursor.fetchall()
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    for label, count in sentiment_rows:
        if label in sentiment_counts:
            sentiment_counts[label] = count
            
    # Top entities extraction (aggregating JSON elements)
    cursor.execute("SELECT entities FROM articles")
    rows = cursor.fetchall()
    
    people_freq = {}
    orgs_freq = {}
    countries_freq = {}
    
    for row in rows:
        try:
            ents = json.loads(row["entities"]) if row["entities"] else {}
            for p in ents.get("people", []):
                people_freq[p] = people_freq.get(p, 0) + 1
            for o in ents.get("orgs", []):
                orgs_freq[o] = orgs_freq.get(o, 0) + 1
            for c in ents.get("countries", []):
                countries_freq[c] = countries_freq.get(c, 0) + 1
        except Exception:
            continue
            
    # Sort and take top 5
    top_people = sorted(people_freq.items(), key=lambda x: x[1], reverse=True)[:5]
    top_orgs = sorted(orgs_freq.items(), key=lambda x: x[1], reverse=True)[:5]
    top_countries = sorted(countries_freq.items(), key=lambda x: x[1], reverse=True)[:5]
    
    conn.close()
    return {
        "total_count": total_count,
        "avg_impact": avg_impact,
        "sentiment_counts": sentiment_counts,
        "top_entities": {
            "people": [{"name": k, "count": v} for k, v in top_people],
            "orgs": [{"name": k, "count": v} for k, v in top_orgs],
            "countries": [{"name": k, "count": v} for k, v in top_countries]
        }
    }
