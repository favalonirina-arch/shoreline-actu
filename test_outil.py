"""Test complet avec de faux services locaux : rien n'est publié. Lancer : python3 test_outil.py"""
import io, json, os, time, subprocess, sys, tempfile, threading, unittest
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import images, outil
from PIL import Image

ICI = Path(__file__).resolve().parent
FAUX = {}

def photo(l, h):
    s = io.BytesIO(); Image.effect_noise((l, h), 60).convert("RGB").save(s, "JPEG", quality=95); return s.getvalue()

def faux_http(*reponses):
    file = list(reponses); return lambda url, **k: (json.dumps(file.pop(0)).encode(), {})


class Serveur(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def rep(self, corps, code=200):
        if not isinstance(corps, bytes): corps = corps.encode() if isinstance(corps, str) else json.dumps(corps).encode()
        self.send_response(code); self.send_header("Content-Length", str(len(corps))); self.end_headers(); self.wfile.write(corps)
    def do_GET(self):
        if self.path == "/flux":
            d = format_datetime(datetime.now(timezone.utc))
            return self.rep(f"<rss><channel><item><title>Port de Toamasina</title><link>{FAUX['base']}/art</link><pubDate>{d}</pubDate><description>Extension</description></item></channel></rss>")
        if self.path == "/art":
            return self.rep("<html>" + "<p>Le port de Toamasina recevra 411 millions de dollars pour son extension selon le ministère concerné.</p>" * FAUX["longueur"])
        if self.path == "/photo": return self.rep(photo(1600, 900))
        if "commons" in self.path:
            pages = {} if FAUX["sans_image"] else {"1": {"title": "File:Port.jpg", "index": 1, "imageinfo": [{"thumburl": FAUX["base"] + "/photo", "descriptionurl": "https://c/port", "width": 1600, "height": 900, "extmetadata": {"LicenseShortName": {"value": "CC0"}, "Artist": {"value": "<a>Ann</a>"}}}]}}
            return self.rep({"query": {"pages": pages}})
        if "/media/" in self.path: return self.rep({"source_url": FAUX["base"] + "/photo"})
        if "_fields=title" in self.path: return self.rep([{"title": {"rendered": "D&eacute;j&agrave; vu"}, "link": "https://site/deja"}])
        if "categories=36" in self.path: return self.rep([{"link": "https://site/en", "title": {"rendered": "E"}, "content": {"rendered": FAUX["publie_en"]}, "featured_media": FAUX["une"]}] if FAUX["publie_en"] else [])
        if "/posts?" in self.path:
            autre = {"link": "https://site/autre", "title": {"rendered": "Autre"}, "content": {"rendered": "<p>rien à voir avec ce sujet du tout aujourd'hui</p>"}, "featured_media": 0}
            return self.rep([autre] + ([{"link": "https://site/article", "title": {"rendered": "Titre changé"}, "content": {"rendered": FAUX["publie"]}, "featured_media": 55}] if FAUX["publie"] else []))
        self.rep("", 404)
    def do_POST(self):
        brut = self.rfile.read(int(self.headers["Content-Length"])); corps = brut.decode(errors="replace")
        FAUX["envois"].append((self.path, corps))
        if "generateContent" in self.path:
            if FAUX["muet"] and "gemini-3.5-flash" in self.path: time.sleep(2); return
            if "numero\"" in corps: r = {"numero": FAUX["choix"], "description": "Vue du port"}
            elif "numeros" in corps: r = {"numeros": [0]}
            elif "recherches\"" in corps: r = {"recherches": ["Toamasina Madagascar"]}
            else:
                r = {"mot_cle": "port de Toamasina", "mots_cles": ["extension"], "titre_seo": "Port de Toamasina", "meta_description": "Le port de Toamasina " + "s'agrandit " * 10, "slug": "Port de Toamasina été", "lien_interne": 0,
                     "titre": "Toamasina s'agrandit", "chapeau": "Un chantier majeur <b>." + FAUX["ajout"], "sources_utilisees": [0, 9], "recherches_image": ["Toamasina port"], "facebook": "fb", "linkedin": "li (test) #RH", "x": "x " * 200,
                     "paragraphes": [f"mot{chr(97+i%26)} suite" for i in range(300)] + [f"Budget de {FAUX['chiffre']} millions."]}
            return self.rep({"candidates": [{"content": {"parts": [{"text": json.dumps(r)}]}}]})
        if self.path.endswith("/issues"): FAUX["pages"].append(json.loads(corps)); return self.rep({"html_url": "https://gh/1"}, 201)
        if self.path == "/uploads": FAUX["depot"] = brut; return self.rep({"id": "img9", "status": "ready"}, 201)
        if self.path == "/buffer":
            d = json.loads(corps)
            if "organizations" in d["query"]: return self.rep({"data": {"account": {"organizations": [{"id": "o1"}]}}})
            if "channels" in d["query"]: return self.rep({"data": {"channels": [{"id": s, "name": s, "service": s, "type": "page"} for s in ("facebook", "linkedin", "twitter")] + FAUX["canaux"]}})
            i = d["variables"]["i"]
            if i["channelId"] == "linkedin" and FAUX["panne_linkedin"]: return self.rep({"data": {"createPost": {"message": "Channel disconnected"}}})
            FAUX["annonces"].append(i); return self.rep({"data": {"createPost": {"post": {"id": "p"}}}})
        self.rep({"id": "1"}, 201)

class Test(unittest.TestCase):
    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Serveur)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        b = f"http://127.0.0.1:{self.srv.server_port}"
        FAUX.update(base=b, envois=[], chiffre="411", panne_linkedin=False, pages=[], publie="", publie_en="", sans_image=False, choix=0, annonces=[], canaux=[], depot=None, muet=False, une=55, longueur=30, ajout="")
        self.d = Path(tempfile.mkdtemp())
        self.env = {**os.environ, "NO_PROXY": "*", "no_proxy": "*", "PAUSE": "0", "CONFIG": str(self.d / "c.json"), "HISTORIQUE": str(self.d / "h.json"),
                    "GEMINI_BASE": b, "BUFFER_BASE": b + "/buffer", "BUFFER_DEPOT_BASE": b, "GITHUB_API_URL": b, "GITHUB_REPOSITORY": "moi/depot", "SORTIE": str(self.d),
                    **{k: "k" for k in "GEMINI_API_KEY GITHUB_TOKEN BUFFER_API_KEY".split()}}
    def tearDown(self): self.srv.shutdown(); self.srv.server_close()
    def lancer(self, cmd):
        c = json.loads((ICI / "config.json").read_text()); b = FAUX["base"]
        c.update(site=b, sources={g: [b + "/flux", b + "/mort"] for g in ("national", "international")}, tendances={g: b + "/flux" for g in ("national", "international")})
        (self.d / "c.json").write_text(json.dumps(c))
        return subprocess.run([sys.executable, "-c", f"import sys,images;images.commons.__defaults__=('{b}/commons',);images.openverse.__defaults__=('{b}/ov',);import outil;sys.argv=['outil','{cmd}'];outil.main()"], cwd=ICI, env=self.env, capture_output=True, text=True)
    def sociaux(self): return [a["channelId"] for a in FAUX["annonces"]]

    def publier(self):
        """Simule l'utilisateur : page du jour, copie dans WordPress avec une petite retouche, puis suivi."""
        r = self.lancer("jour"); self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        FAUX["publie_en"] = "<p>Ajout.</p>" + "".join(f"<p>{p}</p>" for p in json.loads((self.d / "h.json").read_text())[0]["texte"].split("\n")[1:-20])
        return self.lancer("suivi")

    def test_licences(self):
        def page(l): return {"title": "File:a.jpg", "imageinfo": [{"thumburl": "t", "descriptionurl": "d" + l, "extmetadata": {"LicenseShortName": {"value": l}}}]}
        r = images.commons(faux_http({"query": {"pages": {str(i): page(l) for i, l in enumerate(["CC0", "Public domain", "CC BY-SA 4.0", "CC BY 2.0", "GFDL", ""])}}}), "x")
        self.assertEqual(sorted(i["page"] for i in r), ["dCC0", "dPublic domain"])
    def test_allegement(self):
        o = images.alleger(photo(3000, 2500), 800, 420, 80); self.assertEqual(Image.open(io.BytesIO(o)).size, (800, 420))
        petit = Image.open(io.BytesIO(images.alleger(photo(620, 400), 800, 420, 80))); self.assertLessEqual(petit.width, 620)
    def test_page_du_jour(self):
        r = self.lancer("jour"); self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(Image.open(next((self.d / "photos").glob("*.jpg"))).size, (800, 420))
        page = FAUX["pages"][0]; self.assertEqual(page["assignees"], ["moi"])
        for x in ("en français", "en anglais", "Facebook, en anglais :", "LinkedIn, en anglais :", "X, en anglais :", "```text\nToamasina s'agrandit\n```", "photos/", "post-new.php"): self.assertIn(x, page["body"])
        h = (self.d / "page-du-jour.html").read_text(); self.assertIn("data:image/jpeg;base64,", h); self.assertNotIn("/*DONNEES*/", h); self.assertIn("Toamasina s'agrandit", h)
        self.lancer("jour"); self.assertEqual(len(FAUX["pages"]), 1); self.assertEqual(self.sociaux(), [])
    def test_annonce_apres_publication(self):
        self.lancer("jour"); self.lancer("suivi"); self.assertEqual(self.sociaux(), [])
        r = self.publier(); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(sorted(self.sociaux()), ["facebook", "linkedin", "twitter"])
        self.lancer("suivi"); self.assertEqual(len(self.sociaux()), 3)
        t = [a for a in FAUX["annonces"] if a["channelId"] == "twitter"][0]["text"]
        self.assertLessEqual(len(t.split("\n")[0]) + 24, 280); self.assertTrue(t.endswith("https://site/en"))
        self.assertTrue(all(a["assets"] == [{"image": {"id": "img9"}}] for a in FAUX["annonces"])); self.assertTrue(FAUX["depot"])
        self.assertEqual(FAUX["annonces"][0]["metadata"], {"facebook": {"type": "post"}})
    def test_sans_image_a_la_une(self):
        FAUX["une"] = 0; r = self.publier(); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(FAUX["depot"])
        self.assertEqual(FAUX["depot"], next((self.d / "photos").glob("*.jpg")).read_bytes())
        self.assertTrue(all(a["assets"] for a in FAUX["annonces"]))
    def test_verifier_n_annonce_rien(self):
        self.lancer("jour"); r = self.lancer("verifier"); self.assertIn("(en) : pas trouvé", r.stdout); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(self.sociaux(), [])
    def test_annonces_en_anglais_seulement(self):
        self.lancer("jour"); FAUX["publie"] = "".join(f"<p>{x}</p>" for x in json.loads((self.d / "h.json").read_text())[0]["texte"].split("\n"))
        self.lancer("suivi"); self.assertEqual(self.sociaux(), [])  # article français seul : aucune annonce
        FAUX["publie_en"] = FAUX["publie"]; self.lancer("suivi"); self.assertEqual(len(self.sociaux()), 3)
        self.assertEqual(sum("Read the article: https://site/en" in a["text"] for a in FAUX["annonces"]), 2)
        self.assertFalse(any("Lire l" in a["text"] for a in FAUX["annonces"]))
    def test_guet(self):
        self.env.update(GUET_PAUSE="0.2", GUET_DUREE="1"); self.assertIn("Rien à attendre", self.lancer("guet").stdout)
        self.lancer("jour"); r = self.lancer("guet"); self.assertIn("pas encore publié", r.stdout); self.assertEqual((r.returncode, self.sociaux()), (0, []))
        texte = "".join(f"<p>{x}</p>" for x in json.loads((self.d / "h.json").read_text())[0]["texte"].split("\n"))
        self.env["GUET_DUREE"] = "20"; threading.Timer(2, lambda: FAUX.update(publie_en=texte)).start()  # publié pendant la veille
        r = self.lancer("guet"); self.assertIn("Article du jour annoncé", r.stdout, r.stderr); self.assertEqual(len(self.sociaux()), 3)
        self.lancer("guet"); self.assertEqual(len(self.sociaux()), 3)
    def test_guet_buffer_refuse(self):
        self.env.update(GUET_PAUSE="0.1", GUET_DUREE="5"); FAUX["panne_linkedin"] = True; self.publier(); r = self.lancer("guet")
        self.assertNotEqual(r.returncode, 0); self.assertEqual(self.sociaux(), ["facebook", "twitter"])
        FAUX["panne_linkedin"] = False; self.assertEqual(self.lancer("guet").returncode, 0); self.assertEqual(len(self.sociaux()), 3)
    def test_sans_buffer(self):
        self.env["BUFFER_API_KEY"] = ""; r = self.publier(); self.assertEqual((r.returncode, self.sociaux()), (0, []))
        self.assertIn("dans Buffer", FAUX["pages"][0]["body"])
    def test_verification_buffer(self):
        r = self.lancer("buffer"); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("x : trouvé (page)", r.stdout)
        self.assertEqual((FAUX["annonces"], FAUX["depot"]), ([], None))
    def test_deux_comptes_ne_devine_pas(self):
        FAUX["canaux"] = [{"id": "perso", "name": "Profil perso", "service": "linkedin", "type": "profile"}]; r = self.publier()
        self.assertIn("page, profile", r.stderr); self.assertNotIn("Profil perso", r.stderr + r.stdout); self.assertEqual(self.sociaux(), ["facebook", "twitter"])
    def test_aucune_image(self):
        for cas in ({"sans_image": True}, {"sans_image": False, "choix": -1}):
            FAUX.update(cas); (self.d / "h.json").unlink(missing_ok=True); r = self.lancer("jour")
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("visuel créé par l'outil", FAUX["pages"][-1]["body"])
            self.assertEqual(Image.open(self.d / json.loads((self.d / "articles.json").read_text())[0]["image"]["fichier"]).size, (800, 420))
    def test_changer_de_photo(self):
        FAUX["sans_image"] = True; self.lancer("jour"); avant = (self.d / "h.json").read_text()
        lire = lambda: json.loads((self.d / "articles.json").read_text())[0]
        FAUX["sans_image"] = False; r = self.lancer("photo"); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(lire()["image"]["page"], "https://c/port")
        self.lancer("photo"); self.assertEqual((lire()["image"]["page"], lire()["photos_ecartees"]), ("", ["https://c/port"]))  # jamais deux fois la même
        self.assertEqual((self.d / "h.json").read_text(), avant)
    def test_cycle(self):
        self.assertEqual(outil.type_du_jour(json.loads((ICI / "config.json").read_text()), date(2026, 12, 29)), "national")
        c = {"debut_cycle": "2026-12-29", "cycle": ["international", "international", "national"]}
        self.assertEqual([outil.type_du_jour(c, date(2026, 12, 29) + timedelta(i))[0] for i in range(7)], list("iiniini"))
    def test_nombres(self):
        self.assertEqual(outil.nombres("1 200 000 et 1.200.000, 3,5 %"), {"1200000", "3.5"})
    def test_titres_du_site_transmis(self):
        self.lancer("jour"); self.assertTrue(any("Déjà vu" in json.loads(c)["contents"][0]["parts"][0]["text"] for p, c in FAUX["envois"] if "generateContent" in p))
    def test_chiffre_invente_signale(self):
        FAUX["chiffre"] = "999"; self.lancer("jour"); self.assertIn("À vérifier : chiffres absents des sources : 999", FAUX["pages"][0]["body"])
    def test_panne_un_reseau(self):
        FAUX["panne_linkedin"] = True; r = self.publier(); self.assertNotEqual(r.returncode, 0); self.assertIn("linkedin", r.stderr)
        FAUX["panne_linkedin"] = False; self.assertEqual(self.lancer("suivi").returncode, 0)
        self.assertEqual(sorted(self.sociaux()), ["facebook", "linkedin", "twitter"])
    def test_seo_et_sources_non_publiees(self):
        FAUX["ajout"] = " Selon RFI."; self.lancer("jour"); b = FAUX["pages"][0]["body"]
        self.assertIn("port-de-toamasina-ete", b); self.assertIn("média cité dans l'article : RFI", b); self.assertNotIn("Sources :", b)
        a = json.loads((self.d / "articles.json").read_text())[0]; self.assertEqual(a["fr"]["lien_interne"]["lien"], "https://site/deja")
        m = outil.controler_seo({**a["fr"], "titre_seo": "x" * 61}); self.assertTrue(any("titre_seo trop long" in x for x in m)); self.assertEqual(outil.controler_seo({**a["en"], "titre": "Port de Toamasina", "chapeau": "Le port de Toamasina"}), [])
    def test_dates_vagues(self):
        a = {"titre": "", "chapeau": "", "paragraphes": ["Le 25 décembre de l'année dernière"]}
        self.assertTrue(outil.controler_dates(a)); a["paragraphes"] = ["Le 25 décembre 2026"]; self.assertFalse(outil.controler_dates(a))
    def test_sources_trop_courtes(self):
        FAUX["longueur"] = 9; r = self.lancer("jour"); self.assertNotIn("Traceback", r.stderr); self.assertIn("autre sujet", r.stdout)
    def test_modele_muet_passe_au_suivant(self):
        FAUX["muet"] = True; self.env["DELAI_IA"] = "1"; r = self.lancer("jour"); self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(sum("gemini-3.5-flash" in p for p, _ in FAUX["envois"]), 1)
    def test_essai(self):
        r = self.lancer("essai"); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(all("generateContent" in p for p, _ in FAUX["envois"])); (ICI / "apercu.md").unlink()

if __name__ == "__main__": unittest.main()
