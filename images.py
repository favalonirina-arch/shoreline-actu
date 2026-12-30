"""Recherche d'images libres, puis réduction de leur taille."""
import io, json, os, re, time, urllib.parse

OPENVERSE = "https://api.openverse.org/v1/images/"
PEXELS = "https://api.pexels.com/v1/search"
COMMONS = "https://commons.wikimedia.org/w/api.php"
LIBRES = re.compile(r"^(cc0|cc-zero|public domain|pd\b|pdm)", re.I)
FORMATS = ("jpg", "jpeg", "png", "webp")


def sans_balises(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def openverse(http, recherche, base=OPENVERSE):
    q = urllib.parse.urlencode({"q": recherche, "license": "cc0,pdm", "page_size": 20, "mature": "false"})
    rep, _ = http(f"{base}?{q}", delai=30)
    return [{"titre": r.get("title") or recherche, "auteur": r.get("creator") or "",
             "licence": "CC0" if r["license"] == "cc0" else "domaine public",
             "page": r.get("foreign_landing_url") or r["url"], "vignette": r.get("thumbnail") or r["url"],
             "fichier": r["url"], "largeur": r.get("width") or 0, "hauteur": r.get("height") or 0}
            for r in json.loads(rep).get("results", []) if r.get("license") in ("cc0", "pdm")]


def commons(http, recherche, base=COMMONS):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 25,
        "gsrsearch": f"{recherche} filetype:bitmap haslicense:unrestricted", "prop": "imageinfo",
        "iiprop": "url|size|extmetadata", "iiurlwidth": 960})
    rep, _ = http(f"{base}?{q}", delai=30)
    sortie = []
    for p in sorted(json.loads(rep).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        i = (p.get("imageinfo") or [{}])[0]
        meta = {k: sans_balises(str(v.get("value", ""))) for k, v in i.get("extmetadata", {}).items()}
        licence = meta.get("LicenseShortName", "")
        if not LIBRES.match(licence) or not i.get("thumburl"):
            continue
        sortie.append({"titre": re.sub(r"^File:|\.\w+$", "", p["title"]), "auteur": meta.get("Artist", "")[:80],
                       "licence": "CC0" if licence.lower().startswith("cc") else "domaine public",
                       "page": i["descriptionurl"], "vignette": i["thumburl"], "fichier": i["thumburl"],
                       "largeur": i.get("width", 0), "hauteur": i.get("height", 0)})
    return sortie


def pexels(http, recherche, base=PEXELS):
    """Photos gratuites, sans mention obligatoire (licence Pexels). Demande une clé gratuite."""
    if not os.environ.get("PEXELS_API_KEY"):
        return []
    q = urllib.parse.urlencode({"query": recherche, "orientation": "landscape", "per_page": 15})
    rep, _ = http(f"{base}?{q}", None, {"Authorization": os.environ["PEXELS_API_KEY"].strip()}, delai=30)
    return [{"titre": p.get("alt") or recherche, "auteur": p.get("photographer", ""), "licence": "Pexels",
             "page": p["url"], "vignette": p["src"]["medium"], "fichier": p["src"]["large"],
             "largeur": p["width"], "hauteur": p["height"]} for p in json.loads(rep).get("photos", [])]


def chercher(http, recherches, largeur_min, deja=()):
    """Jusqu'à 12 images libres, assez larges et jamais utilisées."""
    trouvees, vues, services = [], set(deja), [commons, openverse, pexels]
    for recherche in recherches[:6]:
        lot = []
        for service in list(services):
            try:
                lot += [i for i in service(http, recherche) if i["page"] not in vues
                        and not 0 < i["largeur"] < largeur_min][:3]
            except Exception as e:
                print(f"Recherche d'image ({service.__name__}) : {str(e)[:120]}")
                services.remove(service)  # ne pas insister auprès d'un service qui refuse
        for i in lot:
            if i["page"] in vues:
                continue
            vues.add(i["page"])
            trouvees.append(i)
        if len(trouvees) >= 12:
            break
        time.sleep(float(os.environ.get("PAUSE", "2")) and 2)
    return trouvees[:12]


def alleger(octets, largeur, hauteur, poids_max_ko):
    """Recadre au centre, réduit et compresse en JPEG, sans jamais agrandir."""
    from PIL import Image, ImageOps
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(octets)))
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        fond = Image.new("RGBA", image.size, "white")
        image = Image.alpha_composite(fond, image)
    image = image.convert("RGB")
    echelle = min(1, image.width / largeur, image.height / hauteur)
    image = ImageOps.fit(image, (max(1, round(largeur * echelle)), max(1, round(hauteur * echelle))),
                         Image.Resampling.LANCZOS)
    for qualite in (82, 74, 66, 58, 50):
        sortie = io.BytesIO()
        image.save(sortie, "JPEG", quality=qualite, optimize=True, progressive=True)
        if sortie.tell() <= poids_max_ko * 1024:
            break
    return sortie.getvalue()


def visuel(largeur, hauteur):
    """Dernier recours : un visuel sobre et sans texte daté, dessiné ici, donc libre de droits."""
    from PIL import Image, ImageDraw, ImageFont
    k = 2  # dessiné en double puis réduit, pour des traits nets
    image = Image.new("RGB", (largeur * k, hauteur * k), "#17414f")
    d = ImageDraw.Draw(image)
    x, y, r = largeur * k * .78, hauteur * k * .5, hauteur * k * .62
    for part in (1, .72, .38):
        d.ellipse((x - r * part, y - r, x + r * part, y + r), outline="#3d7185", width=3 * k)
    d.line((x, y - r, x, y + r), fill="#3d7185", width=3 * k)
    for h in (-.5, 0, .5):
        demi = r * (1 - h * h) ** .5
        d.line((x - demi, y + r * h, x + demi, y + r * h), fill="#3d7185", width=3 * k)
    g = 56 * k
    d.rectangle((g, 118 * k, g + 64 * k, 130 * k), fill="#e3120b")
    d.text((g, 150 * k), "NEWS", fill="white", font=ImageFont.load_default(96 * k))
    d.text((g, 268 * k), "Shoreline Talent", fill="#c6d3d9", font=ImageFont.load_default(34 * k))
    sortie = io.BytesIO()
    image.resize((largeur, hauteur), Image.Resampling.LANCZOS).save(sortie, "JPEG", quality=88, optimize=True)
    return sortie.getvalue()
