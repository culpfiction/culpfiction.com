// culpfiction.com — small enhancements; the site works without them.
(function () {
  // Respect "reduce motion": keep the hero video on its first frame.
  var heroVideo = document.querySelector("video.hero-media");
  if (heroVideo && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    heroVideo.removeAttribute("autoplay");
    heroVideo.pause();
  }

  // Click-to-play videos: swap the still image for the real player.
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".video-play");
    if (!btn) return;
    var box = btn.parentNode;
    var f = document.createElement("iframe");
    f.src = box.getAttribute("data-src");
    f.title = btn.getAttribute("aria-label").replace(/^Play /, "");
    f.allow = "autoplay; fullscreen; picture-in-picture; encrypted-media";
    f.allowFullscreen = true;
    box.innerHTML = "";
    box.appendChild(f);
  });

  // "Watch the reel" opens the reel over the page.
  var dialog = document.querySelector(".reel-dialog");
  var reelLink = document.querySelector("[data-reel]");
  if (dialog && reelLink && dialog.showModal) {
    var frame = dialog.querySelector(".reel-frame");
    reelLink.addEventListener("click", function (e) {
      e.preventDefault();
      frame.innerHTML = '<iframe src="' + reelLink.getAttribute("data-reel") +
        '" title="Reel" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowfullscreen></iframe>';
      dialog.showModal();
    });
    dialog.querySelector(".reel-close").addEventListener("click", function () { dialog.close(); });
    dialog.addEventListener("click", function (e) { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener("close", function () { frame.innerHTML = ""; });
  }

  // Work filters.
  var filters = document.querySelector(".filters");
  if (filters) {
    filters.hidden = false;
    var cards = document.querySelectorAll(".grid .card");
    filters.addEventListener("click", function (e) {
      var chip = e.target.closest(".chip");
      if (!chip) return;
      var key = chip.getAttribute("data-filter");
      filters.querySelectorAll(".chip").forEach(function (c) {
        c.setAttribute("aria-pressed", c === chip ? "true" : "false");
      });
      cards.forEach(function (card) {
        var cats = (card.getAttribute("data-cats") || "").split(" ");
        card.hidden = key !== "all" && cats.indexOf(key) === -1;
      });
    });
  }

  // Cards without a clip flip through stills while hovered.
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.querySelectorAll(".card[data-frames]").forEach(function (card) {
      var srcs = card.getAttribute("data-frames").split(" ");
      var media = card.querySelector(".card-media");
      var img = null, timer = null, n = 0;
      card.addEventListener("mouseenter", function () {
        if (!img) {
          img = document.createElement("img");
          img.className = "card-frame";
          img.alt = "";
          media.appendChild(img);
          srcs.forEach(function (s) { new Image().src = s; }); // preload
        }
        n = 0;
        img.src = srcs[0];
        card.classList.add("flipping");
        timer = setInterval(function () { n = (n + 1) % srcs.length; img.src = srcs[n]; }, 600);
      });
      card.addEventListener("mouseleave", function () {
        clearInterval(timer);
        card.classList.remove("flipping");
      });
    });
  }

  // Short preview clips play while a card is hovered.
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll(".card-preview").forEach(function (v) {
    if (still) return;
    var card = v.closest(".card");
    card.addEventListener("mouseenter", function () { card.classList.add("playing"); v.play().catch(function () {}); });
    card.addEventListener("mouseleave", function () { card.classList.remove("playing"); v.pause(); });
  });
})();
