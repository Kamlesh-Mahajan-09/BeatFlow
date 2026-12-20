import os
import time
import requests
from flask import Flask, render_template, request, jsonify, send_from_directory
import yt_dlp

app = Flask(__name__)

# create static folder if not present
if not os.path.exists("static"):
    os.makedirs("static")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/suggest", methods=["POST"])
def suggest_songs():
    data = request.get_json()
    query = data.get("song", "").strip()

    if not query:
        return jsonify({"error": "Please enter a song name"}), 400

    try:
        domain = ".".join(["itunes", "apple", "com"])
        api_url = f"https://{domain}/search"
        params = {
            "term": query,
            "media": "music",
            "entity": "song",
            "country": "IN",
            "limit": 8
        }
        response = requests.get(api_url, params=params, timeout=10)
        items = response.json().get("results", [])

        results = []
        for item in items:
            artwork = item.get("artworkUrl100", "").replace("100x100bb", "300x300bb")
            duration_ms = item.get("trackTimeMillis", 0)
            total_secs = int(duration_ms // 1000)
            mins = total_secs // 60
            secs = total_secs % 60

            results.append({
                "id": item.get("trackId"),
                "title": item.get("trackName", "Unknown Title"),
                "channel": item.get("artistName", "Unknown Artist"),
                "duration": f"{mins}:{secs:02d}",
                "thumbnail": artwork
            })

        return jsonify({"results": results})
    except Exception as e:
        print("Search error:", e)
        return jsonify({"error": "Could not fetch songs. Check internet connection."}), 500

@app.route("/play", methods=["POST"])
def play_song():
    data = request.get_json()
    song_title = data.get("title", "").strip()
    artist_name = data.get("artist", "").strip()
    thumbnail = data.get("thumbnail", "").strip()

    if not song_title:
        return jsonify({"error": "Invalid song selection"}), 400

    # remove old audio files to save disk space
    for file in os.listdir("static"):
        if file.startswith("song_"):
            try:
                os.remove(os.path.join("static", file))
            except Exception:
                pass

    first_artist = artist_name.split(",")[0].split("&")[0].strip()
    search_query = f"{song_title} {first_artist} audio".strip()
    unique_id = int(time.time())

    ydl_opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": f"static/song_{unique_id}.%(ext)s",
        "default_search": "ytsearch1",
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_query, download=True)
            video_info = info["entries"][0]
            full_path = ydl.prepare_filename(video_info)
            filename = os.path.basename(full_path)

        display_title = f"{song_title} - {artist_name}" if artist_name else song_title

        return jsonify({
            "title": display_title,
            "thumbnail": thumbnail,
            "audio_url": f"/static/{filename}",
            "download_url": f"/download/{filename}?name={song_title}"
        })
    except Exception as e:
        print("Full audio fetch error:", e)
        return jsonify({"error": "Could not load full audio. Check yt-dlp installation."}), 500

@app.route("/download/<filename>")
def download_file(filename):
    song_name = request.args.get("name", "BeatFlow_Song")
    ext = os.path.splitext(filename)[1]
    clean_name = "".join(c for c in song_name if c.isalnum() or c in (" ", "-", "_")).strip()
    download_name = f"{clean_name or 'BeatFlow_Song'}{ext}"
    return send_from_directory("static", filename, as_attachment=True, download_name=download_name)

if __name__ == "__main__":
    app.run(debug=True)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
