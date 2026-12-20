import os
import requests
from flask import Flask, render_template, request, Response, jsonify

app = Flask(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/suggest", methods=["POST"])
def suggest_songs():
    data = request.get_json()
    query = data.get("song", "").strip()

    if not query:
        return jsonify({"error": "Please enter a song name"}), 400

    # 1. Try public JioSaavn API mirrors for full-length songs
    mirrors = [
        "https://" + "saavn.dev/api/search/songs",
        "https://" + "saavn.sumit.co/api/search/songs"
    ]

    for api_endpoint in mirrors:
        try:
            res = requests.get(api_endpoint, params={"query": query, "limit": 8}, headers=HEADERS, timeout=6)
            if res.status_code == 200:
                json_data = res.json()
                songs = json_data.get("data", {}).get("results", [])
                if songs:
                    results = []
                    for item in songs:
                        download_urls = item.get("downloadUrl", [])
                        audio_link = download_urls[-1].get("url", "") if download_urls else ""

                        images = item.get("image", [])
                        thumb_link = images[-1].get("url", "") if images else ""

                        duration_sec = int(item.get("duration") or 0)
                        mins = duration_sec // 60
                        secs = duration_sec % 60

                        artists = item.get("artists", {}).get("primary", [])
                        artist_names = ", ".join([a.get("name", "") for a in artists]) or "Unknown Artist"

                        if audio_link:
                            results.append({
                                "id": item.get("id"),
                                "title": item.get("name", "Unknown Title"),
                                "channel": artist_names,
                                "url": audio_link,
                                "duration": f"{mins}:{secs:02d}",
                                "thumbnail": thumb_link,
                                "is_full": True
                            })

                    if results:
                        return jsonify({"results": results})
        except Exception as e:
            print("Mirror skipped:", api_endpoint, e)

    # 2. Fallback to official iTunes Search API (always works on Render)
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
            preview_url = item.get("previewUrl", "")
            if not preview_url:
                continue

            artwork = item.get("artworkUrl100", "").replace("100x100bb", "300x300bb")
            duration_ms = item.get("trackTimeMillis", 0)
            total_secs = int(duration_ms // 1000)
            mins = total_secs // 60
            secs = total_secs % 60

            results.append({
                "id": item.get("trackId"),
                "title": item.get("trackName", "Unknown Title"),
                "channel": item.get("artistName", "Unknown Artist"),
                "url": preview_url,
                "duration": f"{mins}:{secs:02d}",
                "thumbnail": artwork,
                "is_full": False
            })

        return jsonify({"results": results})
    except Exception as e:
        print("Search error:", e)
        return jsonify({"error": "Could not fetch songs. Check internet connection."}), 500

@app.route("/download")
def download_song():
    audio_url = request.args.get("url", "").strip()
    song_name = request.args.get("name", "BeatFlow_Song").strip()

    if not audio_url:
        return "Invalid download link", 400

    clean_name = "".join(c for c in song_name if c.isalnum() or c in (" ", "-", "_")).strip()
    ext = ".m4a" if ".m4a" in audio_url or ".mp4" in audio_url else ".mp3"
    filename = f"{clean_name or 'BeatFlow_Song'}{ext}"

    try:
        r = requests.get(audio_url, headers=HEADERS, stream=True, timeout=15)
        return Response(
            r.iter_content(chunk_size=8192),
            content_type=r.headers.get("Content-Type", "audio/mpeg"),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception:
        return "Download failed. Try again.", 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
