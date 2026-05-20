from transformers import pipeline
import spacy

# 1. Sentiment Analysis
# Initialize the pipeline globally so it's only loaded once.
try:
    sentiment_pipe = pipeline("text-classification", model="ProsusAI/finbert")
except Exception as e:
    print(f"Failed to load FinBERT model: {e}")
    sentiment_pipe = None

def get_sentiment(text):
    if not sentiment_pipe:
        return {"label": "neutral", "score": 0.0}
    
    # FinBERT max tokens is 512, roughly map to chars for safety
    try:
        result = sentiment_pipe(text[:2000], truncation=True, max_length=512)[0]
        return {
            "label": result["label"],
            "score": round(result["score"], 4)
        }
    except Exception as e:
        print(f"Sentiment error: {e}")
        return {"label": "neutral", "score": 0.0}


# 2. Sector Tagging
SECTOR_KEYWORDS = {
    "energy":     ["oil", "gas", "opec", "crude", "pipeline", "energy"],
    "defense":    ["military", "war", "sanctions", "weapons", "nato", "defense"],
    "tech":       ["semiconductor", "chip", "ai", "cyber", "software", "tech", "technology"],
    "forex":      ["dollar", "ruble", "yuan", "currency", "exchange rate", "forex"],
    "commodities":["gold", "wheat", "copper", "inflation", "supply chain", "commodity"]
}

def tag_sectors(text):
    text_lower = text.lower()
    return [sector for sector, kws in SECTOR_KEYWORDS.items()
            if any(kw in text_lower for kw in kws)]


# 3. Entity Extraction
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Warning: spaCy model 'en_core_web_sm' not found. Entities will be empty. Run: python -m spacy download en_core_web_sm")
    nlp = None

def extract_entities(text):
    if not nlp:
        return {"people": [], "orgs": [], "countries": []}
    
    doc = nlp(text[:1000])
    return {
        "people":  list(set([e.text for e in doc.ents if e.label_ == "PERSON"])),
        "orgs":    list(set([e.text for e in doc.ents if e.label_ == "ORG"])),
        "countries": list(set([e.text for e in doc.ents if e.label_ in ["GPE", "LOC"]]))
    }


# 4. Market Impact Score
def compute_impact_score(sentiment, sectors, entities):
    base = sentiment["score"]
    multiplier = 1.0
    
    if len(sectors) >= 2:
        multiplier += 0.2
    
    if len(entities["countries"]) > 0:
        multiplier += 0.15
        
    if sentiment["label"] == "negative":
        multiplier += 0.1
    elif sentiment["label"] == "positive":
        multiplier += 0.05
        
    return round(min(base * multiplier, 1.0), 4)
