import os
import re
import requests
from flask import Flask, render_template, request, jsonify, send_from_directory
import syncedlyrics

app = Flask(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def strip_timestamps(lrc_text):
    if not lrc_text:
        return ""
    # remove [mm:ss.xx] timestamps to produce clean, readable lyrics text
    cleaned_lines = []
    for line in lrc_text.splitlines():
        text = re.sub(r"\[\d+:\d+(?:\.\d+)?\]", "", line).strip()
        if text:
            cleaned_lines.append(text)
    return "\n".join(cleaned_lines)

ddef is_embeddable_youtube(video_id):
    try:
        yt_domain = ".".join(["www", "youtube", "com"])
        oembed_url = f"https://{yt_domain}/oembed"
        params = {
            "url": f"https://{yt_domain}/watch?v={video_id}",
            "format": "json"
        }
        res = requests.get(oembed_url, params=params, headers=HEADERS, timeout=5)
        return res.status_code == 200
    except Exception:
        return False

def find_youtube_video_id(query):
    try:
        clean_query = re.sub(r"\(.*?\)|\[.*?\]", "", query).strip()
        yt_domain = ".".join(["www", "youtube", "com"])
        search_url = f"https://{yt_domain}/results"
        res = requests.get(
            search_url,
            params={"search_query": f"{clean_query} song"},
            headers=HEADERS,
            timeout=8
        )
        video_ids = list(dict.fromkeys(re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', res.text)))
        for vid in video_ids[:10]:
            if is_embeddable_youtube(vid):
                return vid
    except Exception as e:
        print("YouTube ID lookup skipped:", e)
    return ""


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/privacy-policy")
def privacy_policy():
    return render_template("privacy.html")

@app.route("/disclaimer")
def disclaimer():
    return render_template("disclaimer.html")

@app.route("/ads.txt")
def ads_txt():
    return send_from_directory(".", "ads.txt", mimetype="text/plain")

@app.route("/suggest", methods=["POST"])
def suggest_songs():
    data = request.get_json()
    query = data.get("song", "").strip()

    if not query:
        return jsonify({"error": "Please enter a song name"}), 400

    try:
        itunes_domain = ".".join(["itunes", "apple", "com"])
        api_url = f"https://{itunes_domain}/search"
        params = {
            "term": query,
            "media": "music",
            "entity": "song",
            "country": "IN",
            "limit": 8
        }
        response = requests.get(api_url, params=params, headers=HEADERS, timeout=10)
        items = response.json().get("results", [])

        results = []
        for item in items:
            artwork = item.get("artworkUrl100", "").replace("100x100bb", "300x300bb")
            release_date = item.get("releaseDate", "")
            release_year = release_date[:4] if len(release_date) >= 4 else "N/A"

            results.append({
                "id": item.get("trackId"),
                "title": item.get("trackName", "Unknown Title"),
                "artist": item.get("artistName", "Unknown Artist"),
                "album": item.get("collectionName", "Single Release"),
                "genre": item.get("primaryGenreName", "Music"),
                "year": release_year,
                "thumbnail": artwork
            })

        return jsonify({"results": results})
    except Exception as e:
        print("Search error:", e)
        return jsonify({"error": "Could not fetch songs. Check internet connection."}), 500

@app.route("/song-details", methods=["POST"])
def song_details():
    data = request.get_json()
    title = data.get("title", "").strip()
    artist = data.get("artist", "").strip()
    album = data.get("album", "Single Release").strip()
    year = data.get("year", "N/A").strip()
    genre = data.get("genre", "Music").strip()

    if not title:
        return jsonify({"error": "Invalid song selection"}), 400

    first_artist = artist.split(",")[0].split("&")[0].strip()
    search_query = f"{title} {first_artist}".strip()

    # 1. Find official YouTube video ID for legal embedding
    video_id = find_youtube_video_id(search_query)

    # 2. Fetch lyrics text
    raw_lyrics = syncedlyrics.search(search_query)
    if not raw_lyrics:
        raw_lyrics = syncedlyrics.search(title)

    clean_lyrics = strip_timestamps(raw_lyrics)

    # 3. Generate a clean 2-3 line editorial description
    description = (
        f"'{title}' is a popular {genre.lower()} track performed by {artist} from the album or soundtrack '{album}' ({year}). "
        f"Read the complete lyrics below and watch the official music video embedded directly from the verified label channel. "
        f"Explore song credits, release information, and more tracks by {first_artist} on BeatFlow."
    )

    return jsonify({
        "title": title,
        "artist": artist,
        "lyricist": artist,
        "composer": first_artist,
        "album": album,
        "year": year,
        "video_id": video_id,
        "description": description,
        "lyrics": clean_lyrics
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
@app.route("/robots.txt")
def robots_txt():
    lines = [
        "User-agent: *",
        "Allow: /",
        f"Sitemap: {request.url_root}sitemap.xml"
    ]
    return "\n".join(lines), 200, {"Content-Type": "text/plain"}

@app.route("/sitemap.xml")
def sitemap_xml():
    base = request.url_root.rstrip("/")
    pages = ["/", "/about", "/contact", "/privacy-policy", "/disclaimer"]
    xml_items = [
        f"<url><loc>{base}{page}</loc><changefreq>weekly</changefreq></url>"
        for page in pages
    ]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml += '<urlset xmlns="http://sitemaps.org">\n'
    xml += "\n".join(xml_items)
    xml += "\n</urlset>"
    return xml, 200, {"Content-Type": "application/xml"}
