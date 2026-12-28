(function () {
  var path = window.location.pathname;
  var jsonUrl = "/data/works.json";
  if (/\/es\/works\/?$/.test(path)) jsonUrl = "../../data/works.json";
  else if (/\/works\/?$/.test(path)) jsonUrl = "../data/works.json";
  else if (/\/es\/(?:index\.html)?$/.test(path)) jsonUrl = "../data/works.json";
  else if (/\/supermarket\/(?:index\.html)?$/.test(path) || /\/index\.html$/.test(path) || path === "/") jsonUrl = "./data/works.json";

  fetch(jsonUrl + (jsonUrl.indexOf("?") === -1 ? "?v=" : "&v=") + Date.now(), { cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw new Error("Could not load works.json");
      return response.json();
    })
    .then(function (data) {
      var sourceWorks = data.works || [];
      var works = sourceWorks.slice().sort(function (a, b) {
        return (a.order || 0) - (b.order || 0);
      });
      var cards = document.querySelector(".cards");
      var tiles = document.querySelector(".tiles");
      var index = document.querySelector(".index");
      var isSpanish = /\/es(?:\/|$)/.test(path);
      var isHome = /\/(?:es\/)?(?:index\.html)?$/.test(path) ||
        /\/supermarket\/(?:index\.html)?$/.test(path);

      if (cards) {
        var cardWorks = isHome ? works.slice(0, 5) : works.filter(function (work) { return work.featured; })
          .sort(function (a, b) { return (a.featuredOrder || 0) - (b.featuredOrder || 0); });
        cards.innerHTML = cardWorks
          .map(function (work, position) {
            var workUrl = work.url.replace(/^\/+/, "");
            var imageUrl = work.image.replace(/^\/+/, "");
            if (isSpanish) {
              workUrl = "../" + workUrl;
              imageUrl = "../" + imageUrl;
            }
            return '<a class="card' + (position === 0 ? " card--wide" : "") + '" href="' + workUrl + '">' +
              '<div class="card__figure"><img src="' + imageUrl + '" alt="' + work.alt + '" loading="lazy"></div>' +
              '<h3 class="card__name">' + work.name + '</h3><p class="meta">' + (isSpanish ? "Ver proyecto" : "View project") + '</p></a>';
          }).join("");
      }

      if (tiles) {
        tiles.innerHTML = works.map(function (work) {
          return '<li><a class="tile" href="' + work.url + '">' +
            '<div class="tile__figure"><img src="' + work.image + '" alt="' + work.alt + '" loading="lazy"></div>' +
            '<p class="tile__name">' + work.name + '</p></a></li>';
        }).join("");
      }

      if (index) {
        index.innerHTML = works.map(function (work) {
          return '<li><a class="index__row" href="' + work.url + '" data-img="' + work.image + '">' +
            '<span class="index__name">' + work.name + '</span><span class="index__cue">View project</span></a></li>';
        }).join("");
      }
    })
    .catch(function (error) {
      console.error(error);
    });
})();
