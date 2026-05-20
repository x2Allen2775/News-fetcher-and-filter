import os
import requests
from dotenv import load_dotenv

load_dotenv()

NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

def fetch_raw_news(query="economy OR stocks OR trade", page_size=20):
    if not NEWSAPI_KEY or NEWSAPI_KEY == "your_newsapi_key_here":
        print("Warning: NEWSAPI_KEY is not set or is invalid.")
        return []
        
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": NEWSAPI_KEY
    }
    
    try:
        res = requests.get(url, params=params)
        res.raise_for_status()
        return res.json().get("articles", [])
    except requests.RequestException as e:
        print(f"Error fetching news: {e}")
        return []
