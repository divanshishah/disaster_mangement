import re
import nltk
import logging
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut

nltk.download('stopwords', quiet=True)
nltk.download('punkt',     quiet=True)

from nltk.corpus   import stopwords
from nltk.tokenize import word_tokenize

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STOP_WORDS = set(stopwords.words('english'))

geolocator = Nominatim(user_agent="disaster-management-fyp")

def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'http\S+|www\S+',    '', text)
    text = re.sub(r'@\w+',              '', text)
    text = re.sub(r'#(\w+)',         r'\1', text)
    text = re.sub(r'[^a-zA-Z\s]',      '', text)
    text = re.sub(r'\s+',            ' ', text).strip()
    return text

def remove_stopwords(text: str) -> str:
    tokens = word_tokenize(text)
    filtered = [w for w in tokens if w not in STOP_WORDS]
    return ' '.join(filtered)

def get_coordinates(location_name: str):
    try:
        if not location_name or location_name == "Unknown":
            return None, None
        location = geolocator.geocode(location_name, timeout=5)
        if location:
            return location.latitude, location.longitude
        return None, None
    except GeocoderTimedOut:
        logger.warning(f"Geocoding timed out for: {location_name}")
        return None, None
    except Exception as e:
        logger.error(f"Geocoding error: {e}")
        return None, None

def preprocess_text(text: str) -> dict:
    cleaned      = clean_text(text)
    no_stopwords = remove_stopwords(cleaned)
    return {
        "original"     : text,
        "cleaned"      : cleaned,
        "processed"    : no_stopwords,
        "word_count"   : len(cleaned.split()),
        "is_empty"     : len(cleaned.strip()) == 0,
    }

if __name__ == "__main__":
    sample = "BREAKING: Massive earthquake hits Nepal, hundreds feared dead! #earthquake #Nepal"
    result = preprocess_text(sample)
    print("Original  :", result["original"])
    print("Cleaned   :", result["cleaned"])
    print("Processed :", result["processed"])

    lat, lon = get_coordinates("Nepal")
    print(f"Coordinates: {lat}, {lon}")