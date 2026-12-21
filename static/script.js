var searchBtn = document.getElementById("searchBtn");
var songInput = document.getElementById("songInput");
var statusText = document.getElementById("status");
var songSection = document.getElementById("songSection");
var youtubePlayer = document.getElementById("youtubePlayer");
var videoContainer = document.getElementById("videoContainer");
var suggestionsList = document.getElementById("suggestions-list");
var listHeading = document.getElementById("listHeading");

window.addEventListener("DOMContentLoaded", function() {
    fetchSongs("Arijit Singh", "Featured Song Lyrics");
});

searchBtn.addEventListener("click", function() {
    var query = songInput.value.trim();
    if (query !== "") {
        fetchSongs(query, "Lyrics Search Results for: " + query);
    }
});

songInput.addEventListener("keypress", function(e) {
    if (e.key === "Enter") {
        var query = songInput.value.trim();
        if (query !== "") {
            fetchSongs(query, "Lyrics Search Results for: " + query);
        }
    }
});

var catLinks = document.querySelectorAll(".cat-link[data-query]");
for (var c = 0; c < catLinks.length; c++) {
    catLinks[c].addEventListener("click", function(e) {
        e.preventDefault();

        for (var k = 0; k < catLinks.length; k++) {
            catLinks[k].classList.remove("active-cat");
        }
        this.classList.add("active-cat");

        var catQuery = this.getAttribute("data-query");
        var catTitle = this.innerText;
        fetchSongs(catQuery, catTitle);
    });
}

function fetchSongs(query, headingText) {
    statusText.innerText = "Loading " + headingText + "...";
    listHeading.innerText = headingText;
    suggestionsList.innerHTML = "<p class='loading-msg'>Fetching song catalog...</p>";

    fetch("/suggest", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ song: query })
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        statusText.innerText = "";

        if (data.error || !data.results || data.results.length === 0) {
            suggestionsList.innerHTML = "<p class='loading-msg'>No songs found. Try another search.</p>";
            return;
        }

        suggestionsList.innerHTML = "";

        for (var i = 0; i < data.results.length; i++) {
            (function(item) {
                var card = document.createElement("div");
                card.className = "song-card";

                card.innerHTML =
                    "<img src='" + item.thumbnail + "' alt='Album Art'>" +
                    "<div class='song-details'>" +
                        "<div class='song-name'>" + item.title + "</div>" +
                        "<div class='song-meta'>" + item.artist + " | " + item.album + " (" + item.year + ")</div>" +
                        "<div class='song-action'>Read Lyrics &amp; Watch Official Video</div>" +
                    "</div>";

                card.addEventListener("click", function() {
                    var allCards = document.querySelectorAll(".song-card");
                    for (var j = 0; j < allCards.length; j++) {
                        allCards[j].classList.remove("selected");
                    }
                    card.classList.add("selected");
                    loadSongPage(item);
                });

                suggestionsList.appendChild(card);
            })(data.results[i]);
        }
    })
    .catch(function() {
        statusText.innerText = "Server error. Please try again.";
        suggestionsList.innerHTML = "<p class='loading-msg'>Failed to load songs.</p>";
    });
}

function loadSongPage(songItem) {
    statusText.innerText = "Loading song details and lyrics...";
    songSection.style.display = "block";
    songSection.scrollIntoView({ behavior: "smooth" });

    document.getElementById("songTitle").innerText = songItem.title + " Lyrics";
    document.getElementById("lyricsHeading").innerText = songItem.title + " - Full Song Lyrics";
    document.getElementById("lyricsContent").innerText = "Fetching lyrics...";
    youtubePlayer.src = "";

    fetch("/song-details", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            title: songItem.title,
            artist: songItem.artist,
            album: songItem.album,
            year: songItem.year,
            genre: songItem.genre
        })
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        statusText.innerText = "";

        if (data.error) {
            statusText.innerText = data.error;
            return;
        }

        document.getElementById("songDescription").innerText = data.description;
        document.getElementById("infoTitle").innerText = data.title;
        document.getElementById("infoSinger").innerText = data.artist;
        document.getElementById("infoLyricist").innerText = data.lyricist;
        document.getElementById("infoComposer").innerText = data.composer;
        document.getElementById("infoAlbum").innerText = data.album;
        document.getElementById("infoYear").innerText = data.year;

        if (data.video_id) {
            videoContainer.style.display = "block";
            var ytHost = ["www", "youtube", "com"].join(".");
            youtubePlayer.src = "https://" + ytHost + "/embed/" + data.video_id;
        } else {
            videoContainer.style.display = "none";
        }

        if (data.lyrics && data.lyrics.trim() !== "") {
            document.getElementById("lyricsContent").innerText = data.lyrics;
        } else {
            document.getElementById("lyricsContent").innerText =
                "Full lyrics for '" + data.title + "' are currently being updated by our editorial team. Watch the official music video above for the complete track.";
        }
    })
    .catch(function() {
        statusText.innerText = "Could not load song details.";
    });
}
