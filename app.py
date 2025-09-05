
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import random
import wikipedia
from translation import detect_language, to_english, translate_to
from nlp_engine import preprocess, extract_entities
from utils import init_db, save_message, fetch_history
from config import OPENWEATHER_API_KEY, GEOAPIFY_API_KEY, USER_AGENT, DEFAULT_CITY

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})


init_db()


def classify_intent(lemma_text: str) -> str:
    if any(x in lemma_text for x in ("weather", "temperature", "forecast", "climate")):
        return "weather"
    if any(x in lemma_text for x in ("attraction", "tourist", "place", "sight", "visit", "things to do")):
        return "attraction"
    if any(x in lemma_text for x in ("hotel", "stay", "accommodation", "room")):
        return "hotel"
    if any(x in lemma_text for x in ("restaurant", "eat", "food", "dine")):
        return "restaurant"
    return "general"


def geocode_place(place: str):
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": place, "format": "json", "limit": 1}
        headers = {"User-Agent": USER_AGENT}
        r = requests.get(url, params=params, headers=headers, timeout=8)
        r.raise_for_status()
        data = r.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", place)
    except Exception as e:
        print("Geocode error:", e)
    return None

def fetch_geoapify_places(lat, lon, category="tourism.sights", limit=8):
    """
    Fetch places from Geoapify by category.
    Categories examples:
    - tourism.sights (attractions)
    - tourism.hotel (hotels)
    - catering.restaurant (restaurants)
    """
    try:
        url = "https://api.geoapify.com/v2/places"
        params = {
            "categories": category,
            "filter": f"circle:{lat},{lon},3000",  # Correct order: lat, lon
            "limit": limit,
            "apiKey": GEOAPIFY_API_KEY
        }
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        res = r.json()
        
        return [
            {"name": f["properties"].get("name"), "distance": f["properties"].get("distance")}
            for f in res.get("features", [])
            if f["properties"].get("name")
        ]
    except Exception as e:
        print("Geoapify error:", e)
        return []


def wiki_summary(title_or_query: str, lang="en", sentences=2):
    try:
        if lang == "en":
            return wikipedia.summary(title_or_query, sentences=sentences)
        url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{requests.utils.requote_uri(title_or_query)}"
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=8)
        if r.status_code == 200:
            return r.json().get("extract")
    except Exception as e:
        print("Wiki summary error:", e)
    return None


def get_weather_for(city: str, lang="en"):
    if not OPENWEATHER_API_KEY:
        return None
    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric", "lang": lang}
        r = requests.get(url, params=params, timeout=8)
        if r.status_code != 200:
            return None
        d = r.json()
        desc = d["weather"][0]["description"].capitalize()
        temp = d["main"]["temp"]
        feels = d["main"].get("feels_like")
        parts = [f"{desc}, {temp}°C"]
        if feels is not None:
            parts.append(f"feels like {feels}°C")
        return ", ".join(parts)
    except Exception as e:
        print("Weather error:", e)
    return None


def vary_reply_variants(variants):
    if not variants:
        return ""
    if random.random() < 0.12 and len(variants) > 1:
        a, b = random.sample(variants, 2)
        return f"{a} Also: {b}"
    return random.choice(variants)


@app.route("/api/message", methods=["POST"])
def message():
    payload = request.get_json(force=True)
    user_text = payload.get("message", "").strip()
    target_lang = payload.get("language", "en")

    if not user_text:
        return jsonify({"reply": "Please type a message."}), 400

    save_message("user", user_text)

    detected_lang = detect_language(user_text)
    eng_text, detected_lang = to_english(user_text, src=detected_lang)

    lemmas = preprocess(eng_text)
    ents = extract_entities(eng_text)
    intent = classify_intent(lemmas)

    reply_en = None

    try:
        if intent == "weather":
            city = next((e for e, label in ents if label in ("GPE", "LOC")), None) or payload.get("city") or DEFAULT_CITY
            weather = get_weather_for(city, lang=detected_lang or "en")
            reply_en = f"Current weather in {city}: {weather}" if weather else f"Sorry, couldn't fetch weather for {city}."

        elif intent == "attraction":
            city = next((e for e, label in ents if label == "GPE"), None) or DEFAULT_CITY
            geo = geocode_place(city)
            places = fetch_geoapify_places(*geo[:2], category="tourism.sights") if geo else []
            if places:
                lines = [f"• {p['name']}" for p in places[:6]]
                reply_en = f"Top attractions near {geo[2]}:\n" + "\n".join(lines)
            else:
                reply_en = wiki_summary(f"Tourist attractions in {city}", lang=detected_lang) or f"Sorry, couldn't find attractions for {city}."

        elif intent == "hotel":
            city = next((e for e, label in ents if label == "GPE"), None) or DEFAULT_CITY
            geo = geocode_place(city)
            places = fetch_geoapify_places(*geo[:2], category="tourism.hotel") if geo else []
            if places:
                lines = [f"• {p['name']}" for p in places[:6]]
                reply_en = f"Top hotels in {geo[2]}:\n" + "\n".join(lines)
            else:
                reply_en = wiki_summary(f"Hotels in {city}", lang=detected_lang) or f"Couldn't find hotels for {city}."

        elif intent == "restaurant":
            city = next((e for e, label in ents if label == "GPE"), None) or DEFAULT_CITY
            geo = geocode_place(city)
            places = fetch_geoapify_places(*geo[:2], category="catering.restaurant") if geo else []
            if places:
                lines = [f"• {p['name']}" for p in places[:6]]
                reply_en = f"Top restaurants in {geo[2]}:\n" + "\n".join(lines)
            else:
                reply_en = wiki_summary(f"Restaurants in {city}", lang=detected_lang) or f"Couldn't find restaurants for {city}."

        else:
            main_target = ents[0][0] if ents else " ".join(eng_text.split()[:6])
            reply_en = wiki_summary(main_target, lang=detected_lang) or "Couldn't find info — try asking about a city or place."

    except Exception as e:
        print("Intent handling error:", e)
        reply_en = "Sorry, something went wrong while processing your request."

    final_lang = target_lang or detected_lang or "en"
    reply = translate_to(reply_en, dest=final_lang) if final_lang != "en" else reply_en

    save_message("bot", reply)
    return jsonify({"reply": reply})


if __name__ == "__main__":
    print("Starting Tourism AI Backend on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
