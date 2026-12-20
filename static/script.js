var searchBtn = document.getElementById("searchBtn");
var songInput = document.getElementById("songInput");
var statusText = document.getElementById("status");
var playerSection = document.getElementById("playerSection");
var audioPlayer = document.getElementById("audioPlayer");
var suggestionsList = document.getElementById("suggestions-list");
var listHeading = document.getElementById("listHeading");
var downloadBtn = document.getElementById("downloadBtn");
var modeTag = document.querySelector(".mode-tag");

window.addEventListener("DOMContentLoaded", function() {
    fetchSongs("Arijit Singh", "Latest Release Mp3 Songs");
});

searchBtn.addEventListener("click", function() {
    var query = songInput.value.trim();
    if (query !== "") {
        fetchSongs(query, "Search Results for: " + query);
    }
});

songInput.addEventListener("keypress", function(e) {
    if (e.key === "Enter") {
        var query = songInput.value.trim();
        if (query !== "") {
            fetchSongs(query, "Search Results for: " + query);
        }
    }
});

var catLinks = document.querySelectorAll(".cat-link");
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
    suggestionsList.innerHTML = "<p class='loading-msg'>Fetching songs...</p>";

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
                    "<img src='" + item.thumbnail + "' alt='Cover'>" +
                    "<div class='song-details'>" +
                        "<div class='song-name'>" + item.title + "</div>" +
                        "<div class='song-meta'>" + item.channel + " | Duration: " + item.duration + "</div>" +
                        "<div class='song-action'>Click to Play &amp; Download</div>" +
                    "</div>";

                card.addEventListener("click", function() {
                    var allCards = document.querySelectorAll(".song-card");
                    for (var j = 0; j < allCards.length; j++) {
                        allCards[j].classList.remove("selected");
                    }
                    card.classList.add("selected");
                    playSelectedSong(item);
                });

                suggestionsList.appendChild(card);
            })(data.results[i]);
        }
    })
    .catch(function() {
        statusText.innerText = "Server error. Try again.";
        suggestionsList.innerHTML = "<p class='loading-msg'>Failed to connect to server.</p>";
    });
}

function playSelectedSong(songItem) {
    statusText.innerText = "Loading track...";
    playerSection.style.display = "block";
    playerSection.scrollIntoView({ behavior: "smooth" });

    document.getElementById("songTitle").innerText = songItem.title + " - " + songItem.channel;
    document.getElementById("coverImg").src = songItem.thumbnail;

    if (modeTag) {
        modeTag.innerText = songItem.is_full ? "Full Length Audio" : "Official Audio Preview";
    }

    // Stop and clear the previous song completely before loading the new one
    audioPlayer.pause();
    audioPlayer.removeAttribute("src");
    audioPlayer.load();

    // Set the new song URL and start playback
    audioPlayer.src = songItem.url;
    audioPlayer.load();
    audioPlayer.play().then(function() {
        statusText.innerText = "";
    }).catch(function() {
        statusText.innerText = "Click the play button on the audio bar to start.";
    });

    downloadBtn.href = "/download?url=" + encodeURIComponent(songItem.url) + "&name=" + encodeURIComponent(songItem.title);
}
