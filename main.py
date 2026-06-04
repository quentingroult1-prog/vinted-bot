import requests, time
from datetime import datetime

# ⚙️ CONFIGURATION
TELEGRAM_TOKEN = "8835272594:AAGPQjqUrT7mxg6M6xSmh-khGFY-fOz8l30"
CHAT_ID = "5938657047"
INTERVAL = 60

# États : 2=Neuf sans étiquette, 3=Très bon état, 4=Bon état, 5=Satisfaisant
ETATS = [2, 3, 4, 5]
TAILLES_STD = ["S", "M", "L", "XL"]

RECHERCHES = [
    # (recherche, prix_max, tailles_ou_None)
    ("chemise lin Ralph Lauren",  10,  None),
    ("chemise Ralph Lauren",       7,  TAILLES_STD),
    ("polo Ralph Lauren",          7,  TAILLES_STD),
    ("polo Lacoste",               7,  TAILLES_STD),
    ("gilet zip Ralph Lauren",     7,  TAILLES_STD),
    ("gilet zip Lacoste",          7,  TAILLES_STD),
    ("short Carhartt",            10,  TAILLES_STD),
    ("sweat Carhartt",             7,  TAILLES_STD),
    ("sweat Ralph Lauren",         7,  TAILLES_STD),
    ("pull Ralph Lauren",          7,  TAILLES_STD),
    ("sac a dos The North Face",  20,  None),
    ("sac a dos Carhartt",        15,  None),
    ("sac a dos Nike Elite",      15,  None),
    ("pantalon Carhartt",          7,  TAILLES_STD),
    ("jean Carhartt",              7,  TAILLES_STD),
]

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Referer": "https://www.vinted.fr/",
})

vus = set()

def obtenir_cookie():
    try:
        SESSION.get("https://www.vinted.fr", timeout=10)
        print("🍪 Cookie ok")
    except Exception as e:
        print(f"❌ Cookie : {e}")

def rechercher(query, prix_max, tailles):
    params = {
        "search_text": query,
        "order": "newest_first",
        "per_page": 20,
        "page": 1,
        "price_to": prix_max,
    }
    for e in ETATS:
        params["status_ids[]"] = e
    try:
        r = SESSION.get("https://www.vinted.fr/api/v2/catalog/items", params=params, timeout=15)
        if r.status_code != 200:
            print(f"⚠️ Vinted {r.status_code} pour '{query}'")
            return []
        articles = r.json().get("items", [])
        # Filtre taille côté client si besoin
        if tailles:
            articles = [
                a for a in articles
                if isinstance(a.get("size"), dict)
                and any(t.lower() in a["size"].get("title", "").lower() for t in tailles)
            ]
        return articles
    except Exception as e:
        print(f"❌ Erreur '{query}' : {e}")
        return []

def envoyer_telegram(article, query):
    titre  = article.get("title", "?")
    prix   = article.get("price", "?")
    devise = article.get("currency", "EUR")
    marque = article.get("brand_title", "?")
    taille = article.get("size", {})
    taille_txt = taille.get("title", "?") if isinstance(taille, dict) else "?"
    couleur = article.get("color1", {})
    couleur_txt = couleur.get("title", "?") if isinstance(couleur, dict) else "?"
    url = article.get("url", "")
    if url and not url.startswith("http"):
        url = "https://www.vinted.fr" + url
    photos = article.get("photos", [])
    photo_url = photos[0].get("full_size_url") if photos else None

    texte = (
        f"🛍️ *{titre}*\n"
        f"💶 *{prix} {devise}*\n"
        f"🏷️ {marque}\n"
        f"📐 {taille_txt}\n"
        f"🎨 {couleur_txt}\n"
        f"🔗 [Voir sur Vinted]({url})"
    )

    tg = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
    try:
        if photo_url:
            requests.post(f"{tg}/sendPhoto", data={
                "chat_id": CHAT_ID, "photo": photo_url,
                "caption": texte, "parse_mode": "Markdown"
            }, timeout=10)
        else:
            requests.post(f"{tg}/sendMessage", data={
                "chat_id": CHAT_ID, "text": texte, "parse_mode": "Markdown"
            }, timeout=10)
        print(f"✅ {titre} — {prix}{devise}")
    except Exception as e:
        print(f"❌ Telegram : {e}")

# 🚀 LANCEMENT
obtenir_cookie()
requests.post(
    f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
    data={"chat_id": CHAT_ID, "text": "🤖 *Bot Vinted démarré !*", "parse_mode": "Markdown"}
)
print("🚀 Bot lancé !\n")

cycle = 0
while True:
    cycle += 1
    print(f"🔄 Cycle #{cycle} — {datetime.now().strftime('%H:%M:%S')}")
    for (query, prix, tailles) in RECHERCHES:
        articles = rechercher(query, prix, tailles)
        for art in articles:
            art_id = str(art.get("id", ""))
            if art_id and art_id not in vus:
                vus.add(art_id)
                envoyer_telegram(art, query)
                time.sleep(0.5)
        time.sleep(2)
    if cycle % 10 == 0:
        obtenir_cookie()
    print(f"⏳ Pause {INTERVAL}s...\n")
    time.sleep(INTERVAL)
