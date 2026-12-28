const fs = require("fs");

const html = fs.readFileSync("supermarket/works/index.html", "utf8");
const tilePattern = /<li><a class="tile" href="([^"]+)"\s*>\s*<div class="tile__figure"><img src="([^"]+)" alt="([^"]*)"[^>]*><\/div>\s*<p class="tile__name">(.*?)<\/p>/gs;
const decode = (value) => value
  .replace(/&amp;/g, "&")
  .replace(/&quot;/g, '"')
  .replace(/&lt;/g, "<")
  .replace(/&gt;/g, ">")
  .replace(/&nbsp;/g, " ")
  .replace(/&#39;/g, "'");

const works = [];
let match;
while ((match = tilePattern.exec(html))) {
  const url = match[1];
  const pageName = url.split("/").pop();
  const pagePath = `supermarket/work/${pageName}`;
  let intro = "";
  let quote = "";
  let hero = "";
  let media = [];
  if (fs.existsSync(pagePath)) {
    const page = fs.readFileSync(pagePath, "utf8");
    const introMatch = page.match(/<div class="work__intro"><p>([\s\S]*?)<\/p><\/div>/);
    const quoteMatch = page.match(/<p class="work__quote">([\s\S]*?)<\/p>/);
    const heroMatch = page.match(/<figure class="work__hero"><img src="([^"]+)"/);
    intro = introMatch ? introMatch[1].trim() : "";
    quote = quoteMatch ? quoteMatch[1].trim() : "";
    hero = heroMatch ? heroMatch[1].replace(/^\.\.\//, "/") : "";
    let mediaRegion = "";
    const mediaMatch = page.match(/<div class="work__media">([\s\S]*?)<section class="wrap work__credits"/);
    if (mediaMatch) mediaRegion = mediaMatch[1];
    else {
      const bodyMatch = page.match(/<div class="wrap work__body">([\s\S]*?)<section class="wrap work__credits"/);
      if (bodyMatch) {
        mediaRegion = bodyMatch[1].replace(/<div class="work__intro">[\s\S]*?<\/div>\s*/, "");
      }
    }
    const itemPattern = /<(img|video)\b[^>]*src="([^"]+)"/g;
    let item;
    while ((item = itemPattern.exec(mediaRegion))) {
      const pos = item.index;
      const prefix = mediaRegion.slice(Math.max(0, pos - 180), pos);
      let layout = "full";
      if (prefix.includes("shot--bleed")) layout = "bleed";
      else if (prefix.includes("shots--pair")) layout = "pair";
      media.push({
        src: item[2].replace(/^\.\.\//, "/"),
        type: item[1] === "video" ? "video" : "image",
        layout
      });
    }
  }
  works.push({
    name: decode(match[4].trim()),
    url,
    image: match[2],
    hero: hero.startsWith("/") ? hero : (hero ? "/" + hero : ""),
    alt: decode(match[3]),
    media,
    intro: decode(intro),
    quote: decode(quote),
    order: works.length + 1,
    featured: false,
    featuredOrder: null
  });
}

const home = fs.readFileSync("supermarket/index.html", "utf8");
const cardPattern = /<a class="card(?:\s+card--wide)?\" href="([^"]+)">[\s\S]*?<h3 class="card__name">(.*?)<\/h3>/g;
let featuredOrder = 0;
while ((match = cardPattern.exec(home))) {
  featuredOrder++;
  const url = match[1].startsWith("work/") ? "/" + match[1] : match[1];
  const work = works.find((item) => item.url === url);
  if (work) {
    work.featured = true;
    work.featuredOrder = featuredOrder;
  }
}

fs.mkdirSync("supermarket/data", { recursive: true });
fs.writeFileSync("supermarket/data/works.json", JSON.stringify({ works }, null, 2) + "\n", "utf8");
console.log(`works=${works.length} featured=${featuredOrder}`);
