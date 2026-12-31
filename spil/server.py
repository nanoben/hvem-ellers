#!/usr/bin/env python3
"""Hvem ellers?! Server til fjernsyn og telefoner. Bygger på den motor, som blev lavet til et andet spil.
   python3 server.py             telefoner på samme wifi kan være med
   python3 server.py --kun-her   kun til test på computeren
   På nettet, bag en https-proxy på samme server:
   ADRESSE=https://spil.eksempel.dk/ VAERTSKODE=din-kode python3 server.py
Alt ligger i hukommelsen. Lukkes serveren, er navne, billeder og point væk."""
import copy, base64, datetime, hmac, http.server, io, json, math, os, random, re, secrets, socket, struct, sys, threading, time, zipfile
from http.cookies import SimpleCookie

HER = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 8795))
OFFENTLIG = os.environ.get("ADRESSE", "").rstrip("/")      # sat = spillet ligger på nettet, og fjernsynet kræver kode
VAERTSKODE = os.environ.get("VAERTSKODE", "")
VAERTSPAS, loginfejl, kodefejl = secrets.token_hex(24), [], []
NOEGLE = secrets.token_hex(24)            # kun fjernsynets side får den
MAKS_FOTO, MAKS_SPILLERE, MINDST = 250000, 16, 3
MAKS_SPIL = 12                                 # så mange spil ad gangen
GLEMT, LUKVARSEL = int(os.environ.get("GLEMT", 30 * 60)), 120      # et spil, ingen har spillet i 30 minutter, lukkes. Fjernsynet advarer de sidste to
TID = dict(stem=35, affyr=60)
ZONE = (68, 90)          # ballonen skal ind mellem de to streger, og over den yderste springer den
LAAS, BANG = 1.5, 3          # sekunder, man skal holde bomben, før den kan sendes, og hvor længe braget vises
MAAL = 90                     # skridt til mål i 1, 2, 3, stå
EMOJIER = ("❤️", "🚀", "😂", "🔥", "👏", "🥂", "🎉", "💩")
LIVE_RUNDER, RAAB, DILEMMAER = 3, 5, 5          # så mange tegnere i Tegn og gæt, og sekunder, der råbes
HURTIG = ("bombe", "ballon", "live", "klokke", "faelles", "orden", "raab", "staa")          # her spørger skærmene oftere
# De vilde film i rækkefølge: han bliver mere og mere fuld hen ad aftenen
VILDE = ["prop", "disko", "fuld1", "toaster", "julegris", "kopier", "torsk", "fuld2", "kransekage", "flod", "sofa", "ur", "rummet", "sofaraket", "ristet"]
def rundefilm(o): return {"26": "ja", "47": "tid"}.get(o["nr"]) or dict(tegn="tegn", kamera="foto", stem="peg", quiz="hoved", skriv="skriv", lyd="lyd", bevaegelse="bevaegelse", hold="hold").get(o["gruppe"])
def filmene(): m = os.path.join(HER, "film"); return sorted(f[:-4] for f in os.listdir(m) if f.endswith(".mp4")) if os.path.isdir(m) else []
def stemmerne(): m = os.path.join(HER, "stemme"); return sorted(f[:-4] for f in os.listdir(m) if f.endswith(".mp3")) if os.path.isdir(m) else []
def kraever_sikker(o): return o["gruppe"] == "lyd" or o.get("spil") in ("ryst", "skaal", "hop", "taarn", "labyrint")      # mikrofon og bevægelse virker kun på https
def lydtype(b): return "audio/webm" if b[:4] == b"\x1aE\xdf\xa3" else "audio/mp4" if b[4:8] == b"ftyp" else "audio/ogg" if b[:4] == b"OggS" else "audio/wav" if b[:4] == b"RIFF" else ""
def testlyd(f):
    d = b"".join(int(9000 * math.sin(6.283 * f * n / 8000) * (1 - n / 8000)).to_bytes(2, "little", signed=True) for n in range(8000))
    return b"RIFF" + (36 + len(d)).to_bytes(4, "little") + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 16000, 2, 16) + b"data" + len(d).to_bytes(4, "little") + d
TESTNAVNE = ["Test-Asta", "Test-Bjørn", "Test-Carla", "Test-Ditlev", "Test-Ellen", "Test-Frode", "Test-Gerda", "Test-Holger",
             "Test-Iben", "Test-Jens", "Test-Karla", "Test-Ludvig", "Test-Mille", "Test-Noah"]
TESTSVAR = ["Vinder over støvsugeren i skak", "Mere kage, færre møder", "Det hele på et bræt", "Kongeriget af rene sokker", "Finder fjernbetjeningen i fryseren",
            "Ti trin til at finde sine nøgler", "Bliver venner med en måge", "Kom for sent, men med stil", "Danser polka i Netto", "Lover at læse manualen"]
MEFTER = 45                                    # så længe fejres midnat, før spillet går videre
def nytaar(nu):
    """Det nytår, der er nærmest forude, eller som lige er slået. Dansk tid på nettet, ellers computerens egen"""
    if os.environ.get("MIDNAT"): return float(os.environ["MIDNAT"])
    try: import zoneinfo; z = zoneinfo.ZoneInfo("Europe/Copenhagen") if OFFENTLIG else None
    except Exception: z = None
    t = datetime.datetime.fromtimestamp(nu, z); aar = t.year if (t.month, t.day, t.hour) == (1, 1, 0) else t.year + 1
    return datetime.datetime(aar, 1, 1, tzinfo=z).timestamp()
SABOTAGE = dict(vend="vender skærmen på hovedet for", taage="lægger tåge over skærmen hos", fedt="giver fedtede fingre til", tyv="stjæler point fra")
UDEN_VAED = ("finale", "mission", "mission2", "faelles", "raab", "ballon", "hoved", "live", "ven", "hemmelig")      # her er der ikke én vinder at satse på
HEMMELIGE = ["Hvad er det dummeste, du købte i 2026?", "Hvad har du løjet om i år?", "Hvilken sang hører du kun, når du er alene?", "Hvad er det mærkeligste, du har spist i år?", "Hvad gør du, når ingen kigger?", "Hvad var din værste undskyldning i år?",
             "Hvad har du aldrig fortalt din chef eller lærer?", "Hvad er du unødvendigt god til?", "Hvad er du bange for, selv om det er fjollet?", "Hvad opgav du hurtigst i 2026?", "Hvad brugte du alt for meget tid på i år?", "Hvilken kendt person ville du bytte liv med?",
             "Hvad er det pinligste, der er sket for dig i år?", "Hvad skammer du dig lidt over at kunne lide?"]
TESTHEM = ["En kajak", "Jeg sagde, jeg havde læst bogen", "Aqua. På fuld styrke", "Kold pizza med syltetøj", "Danser med støvsugeren", "Min hund var ked af det", "Løbetræning efter fire minutter", "At folde lagner", "Gæs", "Dronningen, men kun om tirsdagen", "At vælge en film", "Jeg vinkede til en fremmed i ti minutter"]
KOMMENTARER = dict(
    foerer=["{a} overtager føringen. Nyd det. Det varer sjældent.", "Så er det {a}, der fører. {b} lader, som om det er ligegyldigt.", "{a} er foran. Nogen bør kontrollere telefonen."],
    stribe=["{a} vinder igen. Det begynder at blive uhøfligt.", "Endnu en til {a}. Lad nu de andre være med.", "{a} har ikke tænkt sig at dele med nogen."],
    nul=["{n} runder i træk uden point, {a}. Det er næsten en præstation.", "{a} har stadig ikke fået point. Er telefonen tændt?", "{a} sparer kræfterne til næste år."],
    taet=["{a} og {b} ligger helt lige. Det ender med tårer.", "Der er ingenting mellem {a} og {b}. Undtagen den dårlige stemning."],
    stort=["{x} point til {a}. Jeg tæller lige efter.", "{x} point på én gang. {a} har ventet hele året på det her."],
    vej=["{a} fører med {x} point. Resten af jer spiller om andenpladsen.", "{a} er så langt foran, at vi kan se det herfra."],
    fuser=["{a} tændte sin raket og fik ingenting. Smukt.", "{a} brugte raketten på det dér. Modigt."],
    sidst=["{a} ligger sidst. Men nogen skal jo bære de andre.", "{a} nederst på listen. Udsigten er god, for alle er foran."],
    ingen=["Ingen point til nogen. Jeg er stolt af jer alle.", "Nul point over hele linjen. Det har jeg aldrig set før. Jo, sidste år."],
    ellers=["Fint nok. Jeg har set værre. Ikke meget værre.", "Det dér taler vi ikke mere om i morgen.", "Jeg er brød, og selv jeg kunne have gjort det bedre.", "Flot. Eller i hvert fald overstået.", "Det var jeres niveau. Nu ved vi det."])
TREORD = ["Kaffe, kaos, kage", "Næsten altid træt", "Sov for lidt", "Fandt endelig nøglerne", "Mere ost, tak", "Dansede på borde", "Glemte alles fødselsdag", "Overlevede med stil"]
laas = threading.RLock()

class Fejl(Exception):
    def __init__(s, t, k=400, **mere): s.t, s.k, s.mere = t, k, mere

def rens(v, n):
    if not isinstance(v, str): return ""
    return re.sub(r"[\x00-\x1f\x7f<>]+|\s+", " ", v).strip()[:n].strip()
def norm(v): return re.sub(r"[\W_]", "", v.upper())
def jpeg_ok(b, side=800):
    if b[:3] != b"\xff\xd8\xff" or len(b) > MAKS_FOTO: return False
    i = 2
    while i + 9 < len(b) and b[i] == 0xFF:
        if b[i+1] in (0xC0, 0xC1, 0xC2):
            return 0 < int.from_bytes(b[i+5:i+7], "big") <= side and 0 < int.from_bytes(b[i+7:i+9], "big") <= side
        i += 2 + int.from_bytes(b[i+2:i+4], "big")
    return False

def laes_spoergsmaal():
    with open(os.path.join(HER, "spoergsmaal.json"), encoding="utf-8") as f: q = json.load(f)
    for t in ("peg", "hoved", "foto", "skriv", "tegn", "ja"):
        if not q.get(t): sys.exit(f"spoergsmaal.json mangler spørgsmål i '{t}'")
    for x in q["hoved"]:
        if not 2 <= len(x["valg"]) <= 6 or len(set(x["valg"])) != len(x["valg"]): sys.exit("Der skal være 2-6 forskellige svar til: " + x["tekst"])
    return q

class Spil:
    def __init__(s, proeve=None):
        while True:
            s.kode = "".join(secrets.choice("BCDFGHJKMNPRSTVX23456789") for _ in range(4))
            if s.kode not in SPIL: break
        s.til = dict(midnat=True, sabotage=True, vaed=True, kom=True); s.mproev = s.mskip = 0; s.mid = False; s.sagt = {}
        s.egen, s.emojier, s.emotal, s.fest, s.festtal = [], [], 0, [], 0
        s.startet, s.talt = time.time(), False; s.ejere, s.adminkode, s.kodefejl = set(), f"{secrets.randbelow(10000):04d}", []
        s.sp, s.billeder, s.lyde, s.brugt, s.roert, s.proeve = {}, {}, {}, {}, time.time(), proeve; s.tegner = 0
        s.til_lobby()
    def til_lobby(s):
        s.fase, s.trin, s.plan, s.film, s.nr, s.q, s.res, s.frist = "lobby", getattr(s, "trin", 0) + 1, [], [], 0, None, None, 0
        s.fokus_antal, s.paa_antal, s.priser, s.mission, s.pokal = {}, {}, [], None, None
        s.minder, s.vaed_nr, s.vaed, s.ond, s.sab, s.sab_nu, s.offer, s.zip = [], -1, {}, None, None, None, "", None
        s.nulstil_runde()
        holdt = {p["foto"] for p in s.sp.values()}
        s.billeder = {k: v for k, v in s.billeder.items() if k in holdt or any(k == f[1] for f in s.fest)}; s.lyde = {}
        for p in s.sp.values(): p.update(point=0, raket=0, sidst=None, tal={})
    def nulstil_runde(s):
        s.o, s.felt, s.vent, s.svar, s.tider, s.stemmer, s.bidrag = {}, {}, {}, {}, {}, {}, []
        s.omg, s.nu, s.log, s.pl, s.live, s.x, s.res = [], None, [], {}, {}, {}, None

    # ---------- plan ----------
    def kan_spilles(s, k):
        o = OPG[k]; return o.get("min", 3) <= len(s.sp) and (o["type"] != "hemmelig" or len(s.hemmeligheder()) >= 3) and (SIKKER or not kraever_sikker(o)) and (o["type"] != "halve" or sum(bool(p["foto"]) for p in s.sp.values()) >= 4)
    def laeg_plan(s, runder):
        """Ingen opgave to gange i samme spil, og helst ikke de samme som i de seneste spil på serveren"""
        if s.proeve:
            s.plan = [s.proeve] + (["60b"] if s.proeve == "60" else ["25b"] if s.proeve == "25" else [])
        elif s.egen:
            """Spillederens egne opgaver, i den rækkefølge de er valgt. Raketfinalen ligger altid sidst"""
            plan = [k for k in s.egen if k != "63" and s.kan_spilles(k)]
            for k in plan: BRUGT[k] = BRUGT.get(k, 0) + 1
            if "25" in plan: plan.insert(plan.index("25") + 1, "25b")
            if "60" in plan: plan.insert(min(len(plan), plan.index("60") + 3), "60b")
            s.plan = plan + (["63"] if "63" in s.egen else [])
            if not s.plan: raise Fejl(f"Ingen af de valgte opgaver kan spilles med {len(s.sp)} spillere. Vælg nogle andre.")
        else:
            n = len(s.sp); runder = max(3, min(63, runder)); fotos = sum(bool(p["foto"]) for p in s.sp.values())
            kan = [k for k, o in OPG.items() if not o.get("skjult") and k not in ("63", "71") and o.get("min", 3) <= n and (SIKKER or not kraever_sikker(o)) and (o["type"] != "halve" or fotos >= 4)]
            plan, grp, foer = [], {}, None
            while kan and len(plan) < runder - 1:
                k = min(kan, key=lambda k: (OPG[k]["gruppe"] == foer, BRUGT.get(k, 0), grp.get(OPG[k]["gruppe"], 0), random.random()))
                kan.remove(k); plan.append(k)
                if OPG[k].get("familie") and sum(OPG[x].get("familie") == OPG[k]["familie"] for x in plan) >= 2: kan = [x for x in kan if OPG[x].get("familie") != OPG[k]["familie"]]      # højst to bomber på en aften
                foer = OPG[k]["gruppe"]; grp[foer] = grp.get(foer, 0) + 1
            if "16" in plan: plan.remove("16"); plan.insert(max(len(plan) * 3 // 4, 0), "16")      # tidskapslen skal ligge sent
            if len(plan) > 2 and s.kan_spilles("71"): plan.pop(); plan.insert(len(plan) // 3 + 1, "71")      # har I skrevet hemmeligheder i lobbyen, skal de også bruges
            for k in plan: BRUGT[k] = BRUGT.get(k, 0) + 1
            if "25" in plan: plan.insert(plan.index("25") + 1, "25b")
            if "60" in plan: plan.insert(min(len(plan), plan.index("60") + 3), "60b")
            s.plan = plan + ["63"]
        # Rundernes egne film ligger i første halvdel. Derefter kun de vilde, hvor han bliver mere og mere fuld
        har = filmene(); s.film = [None] * len(s.plan); brugt = set()
        for i, k in enumerate(s.plan):
            f = "finale" if k == "63" else rundefilm(OPG[k])
            if f in har and f not in brugt and (k == "63" or s.proeve or (i % 2 == 0 and i < len(s.plan) / 2)): s.film[i] = f; brugt.add(f)
        if not s.proeve:
            fri = [i for i, f in enumerate(s.film) if not f]; v = [f for f in VILDE if f in har]; m = min(len(fri), len(v))
            for j in range(m):
                s.film[fri[round(j * (len(fri) - 1) / max(1, m - 1))]] = v[round(j * (len(v) - 1) / max(1, m - 1))]
    def start(s, runder):
        if s.fase != "lobby": return
        if len(s.sp) < MINDST: raise Fejl(f"I skal være mindst {MINDST} spillere.")
        if not s.plan or any(OPG[k].get("min", 3) > len(s.sp) for k in s.plan): s.laeg_plan(runder)
        s.nr = 0; s.talt = False; s.naeste()

    # ---------- forløb ----------
    def aktive(s):
        graense = 90 if s.fase == "svar" and any(u and u["k"] in ("foto", "tal") for u in s.felt.values()) else 20      # kameraet kan skjule siden længe
        nu = time.time(); return [i for i, p in s.sp.items() if p["set"] > nu - graense]
    def skift(s, fase, sek=0): s.fase = fase; s.trin += 1; s.frist = time.time() + sek if sek else 0
    def traek(s, k, l):
        brugt = s.brugt.setdefault(k, set())
        if len(brugt) >= len(l): brugt.clear()
        i = random.choice([i for i in range(len(l)) if i not in brugt]); brugt.add(i); return l[i]
    def vaelg(s, kan, n, tal=None):
        """De n, der har været mindst på"""
        tal = s.paa_antal if tal is None else tal
        l = list(kan); random.shuffle(l); l.sort(key=lambda i: tal.get(i, 0)); l = l[:n]
        for i in l: tal[i] = tal.get(i, 0) + 1
        return l
    def stand(s):
        """Alt, hvad en opgave kan ændre på, så den kan tages forfra"""
        return copy.deepcopy(dict(nr=s.nr, sp={i: {n: p[n] for n in ("point", "sidst", "tal", "raket")} for i, p in s.sp.items()}, fokus_antal=s.fokus_antal, paa_antal=s.paa_antal, mission=s.mission, pokal=s.pokal))
    def gentag(s, trin):
        """Samme opgave igen med et nyt spørgsmål, hvis der er flere. Point og brugte raketter fra første forsøg gives tilbage"""
        if trin != s.trin or s.fase not in ("svar", "vis", "stem", "afsloer", "resultat"): return
        s.forfra()
    def forfra(s):
        f = s.foer; s.minder = [m for m in s.minder if m["nr"] != f["nr"] + 1]; s.ond = None
        for i, q, v in s.x.get("hem", []):          # hemmelighederne skal kunne gættes igen
            if i in s.sp and q in s.sp[i].get("hembrugt", []): s.sp[i]["hembrugt"].remove(q); s.sp[i]["hem"][q] = v
        s.sab = s.sab_nu or (s.sab if s.fase == "foer" else None); s.sab_nu = None
        for i, p in f["sp"].items():
            if i in s.sp: s.sp[i].update(p)
        s.fokus_antal, s.paa_antal, s.mission, s.pokal = f["fokus_antal"], f["paa_antal"], f["mission"], f["pokal"]
        s.nr = f["nr"] - 1; s.naeste()
    def kan_ekstra(s): return s.fase == "resultat" and not s.proeve and bool(s.q) and s.q["nr"] not in ("60", "60b", "63") and (s.q["type"] != "hemmelig" or len(s.hemmeligheder()) >= 3) and len(s.plan) < 99
    def ekstra(s, trin):
        """Endnu en runde af samme opgave. Pointene bliver stående, og spillet bliver én runde længere"""
        if trin != s.trin or not s.kan_ekstra(): return
        s.plan.insert(s.nr, s.q["nr"]); s.film.insert(s.nr, None); s.naeste()
    def naeste(s):
        if s.nr >= len(s.plan): return s.slut()
        k = s.plan[s.nr]; s.nr += 1; s.foer = s.stand(); s.nulstil_runde()
        o = s.o = OPG[k]; t = o["type"]
        q = s.traek(k, o["tekster"]); q = q if isinstance(q, dict) else dict(tekst=q)
        kan = s.aktive(); kan = kan if len(kan) >= max(2, o.get("min", 3)) else list(s.sp)      # sover telefonerne lidt, må opgaverne ikke blive sprunget over
        if len(kan) < o.get("min", 3) and not s.proeve: return s.naeste()      # for få tilbage til opgaven
        tekst, fokus = q["tekst"], None
        if k == "25b":
            if s.pokal not in s.sp: return s.naeste()
            fokus = s.pokal
        elif "{navn}" in tekst or t == "live": fokus = s.vaelg(kan, 1, s.fokus_antal)[0]
        if fokus: tekst = tekst.replace("{navn}", s.sp[fokus]["navn"])
        s.kan = kan
        s.q = dict(nr=k, navn=o["navn"], ikon=o["ikon"], gruppe=o["gruppe"], type=t, tekst=tekst, hvordan=o.get("hvordan", "").replace("{navn}", s.sp[fokus]["navn"] if fokus else ""),
                   fokus=fokus, valg=q.get("valg", []), ramme=o.get("ramme", ""), billede="")
        s.raa = q; s.vaed = {}
        vaed = s.til["vaed"] and not s.proeve and len(kan) >= 3 and t not in UDEN_VAED and (s.nr == s.vaed_nr or s.nr >= 3 and s.nr - s.vaed_nr >= 4)      # hver fjerde runde
        if vaed: s.vaed_nr = s.nr
        s.q["vaed"] = bool(vaed)
        s.skift("foer", 20 if vaed else 8 + min(4, len(s.q["tekst"] + s.q["hvordan"]) / 45))      # tid til at læse opgaven, før uret går i gang
    def gaa_i_gang(s):
        k = s.q["nr"]; t = s.q["type"]
        s.kan = [i for i in s.kan if i in s.sp]
        if len(s.kan) < s.o.get("min", 3) and not s.proeve: s.kan = list(s.sp)
        getattr(s, "beg_" + t)()
        if s.fase == "slut" or s.q["nr"] != k: return
        if not any(s.felt.values()): return s.faerdig([dict(k="tekst", v="Opgaven kunne ikke spilles denne gang.")])
        s.ond = None
        if s.sab and (s.sab["hvad"] == "tyv" or s.sab["mod"] not in s.sp): s.sab = None
        if s.sab and s.felt.get(s.sab["mod"]): s.sab_nu, s.sab = s.sab, None      # er offeret ikke på, venter den til næste gang
        s.skift("svar", s.sek())
    def sek(s): return s.o.get("sek") or dict(tegn=100, foto=90, skriv=75, lyd=60, tal=60).get(s.o.get("ind"), 45)
    def ui(s, **mere):
        """Det, telefonen skal vise for at tage imod et bidrag"""
        o = s.o; ind = o["ind"]
        u = dict(k=ind, tekst=s.q["tekst"])
        if ind == "tegn": u.update(blind=bool(o.get("blind")), bund=s.sp[s.q["fokus"]]["foto"] if o.get("paa") == "selfie" and s.q["fokus"] else "", skabelon=o.get("skabelon", ""))
        if ind == "foto": u.update(kamera=o.get("kamera", ""))
        if ind == "skriv": u.update(maks=90, emoji=bool(o.get("emoji")))
        if ind == "liste": u.update(felter=o["felter"])
        if ind == "tal": u.update(enhed=o.get("enhed", ""))
        if ind == "lyd": u.update(sek=o["laengde"])
        return dict(u, **mere)
    def heat(s, uden=()):
        """10 eller flere: kun nogle er på, og resten satser på vinderen"""
        kan = [i for i in s.kan if i not in uden]
        return s.vaelg(kan, s.o.get("heat") or dict(tegn=4, foto=6, skriv=6, lyd=5).get(s.o.get("ind"), 6)) if len(kan) >= 10 else kan

    # ---------- midnat, sabotage, væddemål og hemmeligheder ----------
    def midnat_rest(s):
        """Sekunder til midnat. Negativ lige efter. None, når det ikke er aktuelt"""
        nu = time.time()
        if s.mproev and s.mskip != s.mproev and nu < s.mproev + MEFTER: return s.mproev - nu
        if not s.til["midnat"]: return None
        t = nytaar(nu); rest = t - nu
        return rest if s.mskip != t and -MEFTER < rest <= 1800 else None
    def midnat_tik(s):
        """Fra et minut før står spillet stille. Bagefter begynder den afbrudte runde forfra, og alle beholder deres point"""
        rest = s.midnat_rest()
        if rest is not None and rest <= 60 and (s.mid or s.fase != "affyr"): 
            s.mid = True; s.roert = nu = time.time()
            for p in s.sp.values():
                if p.get("test"): p["set"] = nu
            return True
        if s.mid:
            s.mid = False
            if s.fase in ("foer", "svar", "vis", "stem", "afsloer"): s.forfra()
        return False
    def hemmeligheder(s): return [(i, q, v) for i, p in s.sp.items() for q, v in list(p.get("hem", {}).items())[:1]]
    def hem_spoerg(s, p):
        if "hemq" not in p or p["hemq"] in p.get("hem", {}) or p["hemq"] in p.get("hembrugt", []):
            p["hemq"] = random.choice([n for n in range(len(HEMMELIGE)) if n not in p.get("hem", {}) and n not in p.get("hembrugt", []) and n != p.get("hemq")] or [0])
        return p["hemq"]
    def beg_hemmelig(s):
        l = s.hemmeligheder(); random.shuffle(l)
        if len(l) < 2: return s.naeste()
        s.x["hem"] = l[:5]; s.felt = {i: dict(k="knap", tekst="Klar til at gætte?", knap="Klar") for i in s.kan}
    def slut_hemmelig(s):
        l = [x for x in s.x["hem"] if x[0] in s.sp]
        for i, q, v in l:
            p = s.sp[i]; p["hem"].pop(q, None); p.setdefault("hembrugt", []).append(q)
            s.omg.append(dict(titel=HEMMELIGE[q], vis=dict(t="tekst", v=v), valg=s.personvalg(i, list(s.sp)), facit=i, uden=[i], af=i, point=5, sek=25))
        s.naeste_omg() if s.omg else s.faerdig([dict(k="tekst", v="Hemmelighederne slap ud ad bagdøren.")])
    def kommentar(s, foer):
        """Én tør bemærkning om det, der faktisk skete"""
        l = s.stilling(); n = {i: p["navn"] for i, p in s.sp.items()}; kan = []
        if len(l) < 3 or s.proeve or not s.til["kom"]: return ""
        plus = {i: p["sidst"]["plus"] for i, p in s.sp.items()}; top = max(plus.values()); foerst = [i for i in plus if plus[i] == top]; a, b = l[0], l[1]
        for i, p in s.sp.items():
            t = p["tal"]; t["_nul"] = 0 if plus[i] else t.get("_nul", 0) + 1; t["_sejr"] = t.get("_sejr", 0) + 1 if top and foerst == [i] else 0
        if not top: kan.append(("ingen", {}))
        if s.nr > 1 and foer and a["point"] > b["point"] and foer != a["id"]: kan.append(("foerer", dict(a=a["navn"], b=n.get(foer, b["navn"]))))
        kan += [("fuser", dict(a=n[i])) for i, p in s.sp.items() if p["sidst"]["raket"] and not plus[i]]
        kan += [("stribe", dict(a=n[i])) for i, p in s.sp.items() if p["tal"]["_sejr"] >= 2]
        kan += [("nul", dict(a=n[i], n=("", "", "", "Tre", "Fire", "Fem", "Seks")[min(6, p["tal"]["_nul"])])) for i, p in s.sp.items() if p["tal"]["_nul"] >= 3][:1]
        if s.nr > 2 and a["point"] == b["point"] and a["point"] and l[2]["point"] < a["point"]: kan.append(("taet", dict(a=a["navn"], b=b["navn"])))
        if top >= 15 and len(foerst) == 1: kan.append(("stort", dict(a=n[foerst[0]], x=top)))
        if a["point"] - b["point"] >= 25: kan.append(("vej", dict(a=a["navn"], x=a["point"] - b["point"])))
        if s.nr > 3 and l[-1]["point"] < l[-2]["point"]: kan.append(("sidst", dict(a=l[-1]["navn"])))
        kan = [k for k in kan if s.sagt.get(k[0], -9) < s.nr - 2] or [("ellers", {})]      # ikke den samme slags hele tiden
        slags, ord_ = kan[0]; s.sagt[slags] = s.nr; return s.traek("kom_" + slags, KOMMENTARER[slags]).format(**ord_)
    def efter_runden(s):
        """Væddemålene gøres op, og den, der ligger alene i bunden, får en ond knap"""
        ud = {}
        if s.q.get("vaed"):
            top = max((x for x, _ in s.pl.values()), default=0); vandt = [i for i, (x, _) in s.pl.items() if x == top and top]
            for i, v in s.vaed.items():
                if i not in s.sp: continue
                ud[i] = 10 if v in vandt else 0 if v not in s.pl else -min(5, s.sp[i]["point"])
                s.sp[i]["point"] += ud[i]; s.sp[i]["sidst"]["vaed"] = ud[i]
        s.sab_nu = s.ond = None; l = s.stilling()
        if s.til["sabotage"] and not s.proeve and s.nr >= 2 and s.nr < len(s.plan) and s.plan[s.nr] != "63" and len(l) >= 3 and l[0]["point"] > l[-1]["point"]:
            bund = [x["id"] for x in l if x["point"] == l[-1]["point"]]; her = [i for i in bund if i in s.aktive()]
            if her and len(bund) <= max(1, len(l) // 2): s.ond = random.choice(her); s.sp[s.ond]["ondfra"] = time.time()
        return ud
    def saboter(s, i, hvad, mod):
        if s.ond != i or s.fase not in ("resultat", "foer"): raise Fejl("For sent. Se op!", 409)
        if hvad not in SABOTAGE or mod not in s.sp or mod == i: raise Fejl("Ugyldigt valg")
        if mod == s.offer and len(s.sp) > 2: raise Fejl("Den spiller er lige blevet ramt. Vælg en anden.")
        s.sab = dict(af=i, mod=mod, hvad=hvad, tekst=f"{s.sp[i]['navn']} {SABOTAGE[hvad]} {s.sp[mod]['navn']}!"); s.offer = mod; s.ond = None
        if hvad == "tyv": n = min(5, s.sp[mod]["point"]); s.sp[mod]["point"] -= n; s.sp[i]["point"] += n; s.sab["n"] = n
    def husk(s, blokke):
        """Rundens billeder og svar gemmes til filmen, der vises til sidst"""
        l = next((b["l"] for b in blokke if b["k"] == "bidrag"), None) or s.bidrag
        for b in l:
            if b.get("t") not in ("foto", "halv", "tekst") or b.get("af") not in s.sp or len(s.minder) >= 160: continue
            s.minder.append(dict(nr=s.nr, t=b["t"], v=b["v"], hvem=b.get("navne") or s.sp[b["af"]]["navn"], tekst=s.q["tekst"], top=bool(b.get("top")), n=b.get("n"), tegn=s.q["gruppe"] != "kamera"))
    def albummet(s):
        l = [p["foto"] for p in s.sp.values()] + [f[1] for f in s.fest]
        for m in s.minder: l += [m["v"]] if m["t"] == "foto" else m["v"] if m["t"] == "halv" else []
        return [k for k in dict.fromkeys(l) if k in s.billeder][:150]

    # ---------- opgavernes begyndelse ----------
    def beg_bidrag(s):
        if s.o.get("billede"):
            b = [p["foto"] for p in s.sp.values() if p["foto"]]; s.q["billede"] = random.choice(b) if b else "scene"
        s.felt = {i: s.ui() for i in s.heat()}
    def beg_gaetejer(s): s.felt = {i: s.ui() for i in s.kan}
    def beg_finale(s): s.felt = {i: s.ui(sort=True) for i in s.sp}
    def beg_tur(s):
        s.x = dict(raekke=s.vaelg(s.kan, s.o.get("heat", 6)), n=0, dele=[s.q["tekst"]] if s.o["ind"] == "skriv" else []); s.tur_ui()
    def tur_ui(s):
        x = s.x; i = x["raekke"][x["n"]]; s.svar = {}
        u = s.ui()
        if s.o["ind"] == "tegn": u["bund"] = x["dele"][-1] if x["dele"] else ""; s.live = {"tur": u["bund"]} if u["bund"] else {}
        else: u.update(tekst="Skriv den næste sætning", foer=x["dele"][-1])
        s.felt = {i: u}; s.q["paa"] = i
        s.vent = {j: "Om lidt er det dig" if j in x["raekke"][x["n"] + 1:] else "Se op" for j in s.sp if j != i}
    def grupper(s, stoer=2):
        l = list(s.kan); random.shuffle(l); g = [l[n:n + stoer] for n in range(0, len(l), stoer)]
        if len(g) > 1 and len(g[-1]) < stoer: rest = g.pop(); g[-1] += rest
        return g
    def navne(s, ids): return " og ".join(s.sp[i]["navn"] for i in ids if i in s.sp)
    def beg_halv(s):
        l = list(s.kan); random.shuffle(l); s.x = dict(par=[l[n:n + 2] for n in range(0, len(l) - 1, 2)][:5])
        for a, b in s.x["par"]:
            for i, side, m in ((a, "venstre", b), (b, "højre", a)): s.felt[i] = s.ui(side=side, makker=s.sp[m]["navn"], note=f"Du tegner den {side} halvdel af motivet")
    def beg_live(s):
        s.x = dict(runde=1, pause=0, sidste=None, vist=[], ramt={}); s.live_ny()
    def live_ny(s):
        """Hver runde har sin egen tegner og sit eget ord"""
        ord_ = s.traek("ord", s.o["ord"]); andre = random.sample([x for x in s.o["ord"] if x != ord_], 5); f = s.q["fokus"]
        valg = andre + [ord_]; random.shuffle(valg); s.x.update(ord=ord_, pause=0); s.svar, s.tider, s.vent, s.live = {}, {}, {}, {}
        s.q.update(tekst=f"Hvad tegner {s.sp[f]['navn']}?", hvordan=f"Tegning {s.x['runde']} af {LIVE_RUNDER}. Hurtigst gæt giver flest point.")
        s.felt = {i: dict(k="valg", tekst=s.q["tekst"], valg=valg, laas=True) for i in s.kan if i != f}
        s.felt[f] = dict(k="tegn", tekst="Tegn: " + ord_, bund="", live=True, note="De andre ser stregen med det samme. Ingen bogstaver!")
    def live_tegner(s):
        """Den næste tegner er en, der ikke har tegnet endnu, hvis det kan lade sig gøre"""
        har = [v["af"] for v in s.x["vist"]]; kan = [i for i in s.aktive() if i in s.kan] or [i for i in s.kan if i in s.sp] or list(s.sp)
        s.q["fokus"] = s.vaelg([i for i in kan if i not in har] or kan, 1, s.fokus_antal)[0]
    def live_pause(s, sek=7):
        s.x["pause"] = time.time() + sek; s.felt = {}; s.vent = {i: "Du skal tegne om lidt!" if i == s.q["fokus"] else s.q["tekst"] for i in s.sp}; s.skift("svar")
    def beg_hold(s):
        s.x = dict(par=s.grupper(s.o["stoer"]))
        for g in s.x["par"]:
            s.felt[g[0]] = s.ui(note="Du er på hold med " + s.navne(g[1:]) + ". Få en anden til at tage billedet.")
            for i in g[1:]: s.vent[i] = "Find " + s.sp[g[0]]["navn"] + "! I er på hold: " + s.q["tekst"]
    def beg_ven(s):
        s.x = dict(par=s.grupper())
        for g in s.x["par"]:
            s.felt[g[0]] = s.ui(tekst="Find " + s.navne(g[1:]) + "!", note="Tag et billede med jer begge på. Skynd jer!")
            for i in g[1:]: s.vent[i] = "Find " + s.sp[g[0]]["navn"] + "! I skal på samme billede."
    def beg_zoom(s): s.felt = {s.q["fokus"]: s.ui(tekst="Tag et nærbillede af noget i stuen", note="Gå tæt på. De andre må ikke se det.")}; s.x = dict(skridt=1)
    def beg_halve(s):
        l = [i for i in s.sp if s.sp[i]["foto"]]
        if len(l) < 4: return s.naeste()
        par = [(a, b) for n, a in enumerate(l) for b in l[n + 1:]]; random.shuffle(par)
        for a, b in par[:3]:
            valg = [(a, b)] + random.sample([p for p in par if p != (a, b)], 3); random.shuffle(valg)
            s.omg.append(dict(titel="Hvem er de to?", vis=dict(t="halve", v=[s.sp[a]["foto"], s.sp[b]["foto"]]), valg=[dict(id="+".join(p), v=s.navne(p), t="tekst") for p in valg], facit="+".join((a, b)), point=5, sek=22))
        s.felt = {i: dict(k="knap", tekst="Klar til at gætte?", knap="Klar") for i in s.kan}
    def beg_tal2027(s):
        l = s.vaelg(s.kan, 4); s.x = dict(cifre=l)
        s.felt = {i: s.ui(tekst=f"Form tallet {c} med kroppen", note="Få en af de andre til at tage billedet.") for i, c in zip(l, "2027")}
    def beg_peg(s): s.felt = {i: dict(k="folk", tekst=s.q["tekst"], ids=[j for j in s.sp if j != i]) for i in s.sp}
    def beg_ja(s): s.felt = {i: dict(k="ja", tekst=s.q["tekst"], antal=len(s.sp)) for i in s.sp}
    def beg_loegn(s): s.felt = {i: s.ui() for i in s.kan}
    def beg_rang(s):
        l = s.vaelg(s.kan, 5); s.x = dict(l=l); s.felt = {i: dict(k="rang", tekst=s.q["tekst"], ids=l) for i in s.sp}
    def beg_hoved(s): s.x = dict(runde=1, ramt={}, var=[s.q["fokus"]]); s.dilemma()
    def dilemma(s):
        """Fem dilemmaer i træk om hver sin person. Svaret vises efter hvert"""
        f = s.q["fokus"]; s.svar, s.tider, s.vent = {}, {}, {}; s.q["hvordan"] = f"Dilemma {s.x['runde']} af {DILEMMAER}. {s.sp[f]['navn']} svarer selv, og alle andre gætter."
        s.felt = {i: dict(k="valg", tekst=s.q["tekst"], valg=s.q["valg"], note="Det handler om dig! Svar ærligt" if i == f else "Gæt, hvad personen selv svarer") for i in s.sp}
    def naeste_dilemma(s):
        x = s.x
        if x["runde"] >= DILEMMAER: return s.dilemma_slut()
        x["runde"] += 1; kan = [i for i in s.aktive() if i in s.sp] or list(s.sp)
        f = s.vaelg([i for i in kan if i not in x["var"]] or [i for i in kan if i != x["var"][-1]] or kan, 1, s.fokus_antal)[0]; x["var"].append(f)
        q = s.traek(s.q["nr"], s.o["tekster"]); s.q.update(fokus=f, tekst=q["tekst"].replace("{navn}", s.sp[f]["navn"]), valg=q["valg"]); s.dilemma(); s.skift("svar", s.sek())
    def dilemma_slut(s):
        r = {i: n for i, n in s.x["ramt"].items() if i in s.sp}; top = max(r.values(), default=0); s.q.update(tekst="Hvem kender de andre bedst?", hvordan="", fokus=None)
        for i in s.sp:
            a = s.pl.get(i, (0, ""))[0]; s.pl[i] = (a, f"Du gættede {r[i]} rigtigt" if r.get(i) else "Nogen kender dig!" if a else "Du kender dem ikke godt nok endnu.")
        s.faerdig([dict(k="folk", l=[dict(id=i, under=f"{n} rigtig{'e' if n != 1 else ''}", top=n == top) for i, n in sorted(r.items(), key=lambda v: -v[1])])] if r else [dict(k="tekst", v="Ingen gættede rigtigt. I må tale mere sammen!")])
    def beg_par(s):
        a, b = s.vaelg(s.kan, 2, s.fokus_antal); sp = random.sample(s.o["spoerg"], 3); s.x = dict(par=[a, b], spoerg=sp); s.q["tekst"] = f"Hvor enige er {s.navne([a, b])}?"
        s.felt = {i: dict(k="valg", tekst=f"Hvor mange af tre spørgsmål er {s.navne([a, b])} enige om?", valg=["0", "1", "2", "3"]) for i in s.sp}
        for i in (a, b): s.felt[i] = dict(k="flere", tekst=f"Dig og {s.sp[b if i == a else a]['navn']}. Svar uden at kigge på hinanden", spoerg=sp, valg=[a, b])
    def beg_flest(s): s.felt = {i: s.ui() for i in s.kan}
    def beg_aegte(s):
        f = s.q["fokus"]; s.felt = {i: s.ui() for i in s.heat((f,))}; s.felt[f] = s.ui(tekst="Skriv dit ægte nytårsforsæt", note="De andre skriver falske og skal finde dit.")
    def beg_madlibs(s):
        h = list(enumerate(s.o["huller"])); random.shuffle(h); d = {i: [] for i in s.kan}
        for n, x in enumerate(h): d[s.kan[n % len(s.kan)]].append(x)
        s.x = dict(d={i: [n for n, _ in l] for i, l in d.items()})
        s.felt = {i: dict(k="liste", tekst=s.q["tekst"], felter=[t for _, t in l]) for i, l in d.items() if l}
    def beg_maal(s):
        s.felt = {i: dict(k="maal", spil=s.o["spil"], tekst=s.q["tekst"], hvordan=s.q["hvordan"], enhed=s.o.get("enhed", "")) for i in s.sp}
        if s.o["spil"] == "lunte": s.x.update(laengde=round(random.uniform(7, 12), 2), fase=round(random.uniform(0, 6), 2), lunte={}, bot={}); [u.update(laengde=s.x["laengde"], fase=s.x["fase"]) for u in s.felt.values()]
        if s.o.get("hold"): s.to_hold()
    def to_hold(s):
        l = list(s.kan); random.shuffle(l); m = (len(l) + 1) // 2; s.x["hold"] = [l[:m], l[m:]]
        for n, h in enumerate(s.x["hold"]):
            for i in h: s.felt[i]["note"] = f"Du er på hold {('Guld', 'Koral')[n]}"
    def beg_nyn(s):
        l = s.vaelg(s.kan, 3); sange = random.sample(s.o["sange"], len(l)); s.x = dict(sang=dict(zip(l, sange)))
        s.felt = {i: s.ui(tekst="Nyn: " + s.x["sang"][i], note="Kun nynne. Ingen ord!") for i in l}
    def beg_klokke(s):
        slag, t = [], 5.0
        for _ in range(12): slag.append(round(t, 2)); t += random.choice([.7, .9, 1.2, 1.2, 1.7, 2.4])
        s.x = dict(start=time.time(), slag=slag, snyd=[round(random.uniform(slag[4], slag[10]) + .33, 2) for _ in range(2)])
        s.felt = {i: dict(k="tryk", tekst="Tryk på slag 12!", knap="NU!") for i in s.sp}
    def beg_bombe(s):
        v = s.o["variant"]; l = list(s.kan); random.shuffle(l); n = 2 if v == "to" or v == "sidste" and len(l) > 7 else 1
        s.x = dict(variant=v, bomber=[dict(i=i, sendt=time.time()) for i in l[:n]], lever=l, ude=[], point={}, sidst=time.time(), bang=[], kode={})
        s.x["spring"] = time.time() + (random.uniform(9, 16) if v == "sidste" else s.kodetid(len(l)) if v == "kode" else random.uniform(20, 40))
        s.felt = {i: dict(k="bombe", tekst="Send bomben videre!", ids=l) for i in l}
        for b in s.x["bomber"]: s.ny_kode(b["i"])
    def kodetid(s, n): return random.uniform(6, 9) if n > 8 else random.uniform(8, 14)      # er I mange, springer den hurtigere, så det ikke trækker ud
    def ny_kode(s, i):
        if s.x["variant"] != "kode": return
        a, b = random.randint(1, 5), random.randint(1, 5); f = a + b; valg = random.sample([x for x in range(max(1, f - 3), f + 4) if x != f], 2) + [f]; random.shuffle(valg)
        s.x["kode"][i] = dict(tekst=f"{a} + {b} = ?", valg=valg, facit=f, loest=False)
    def regnestykke(s):
        """Det, som fjernsynet og de andre ser, mens bombeholderen regner"""
        if s.x["variant"] != "kode": return None
        i = s.x["bomber"][0]["i"]; k = s.x["kode"].get(i)
        return dict(navn=s.sp[i]["navn"], tekst=k["tekst"] if k and not k["loest"] else "") if i in s.sp else None
    def bombetid(s): return round(max(0, s.x["spring"] - time.time()), 2) if s.x["variant"] == "sidste" else None      # her må alle se, hvornår den springer
    def har_bombe(s, i): return any(b["i"] == i for b in s.x["bomber"])
    def beg_ballon(s):
        s.felt = {i: dict(k="pump", tekst="Pump!") for i in s.kan}; s.to_hold(); s.x.update(luft=[0, 0], sidst=time.time(), taber=None, bang=0, start=time.time() + 3)
    def beg_faelles(s):
        s.x = dict(forsoeg=1, bedst=None, sidste=None, pause=0, klar=True, start=0)
        s.felt = {i: dict(k="knap", skaal=True, tekst="Glas i den ene hånd, telefon i den anden", knap="Jeg er klar") for i in s.kan}
    def skaal_klar(s):
        a = [i for i in s.aktive() if i in s.kan] or s.kan; s.svar, s.tider, s.vent = {}, {}, {}; s.x.update(pause=0, klar=False, start=time.time() + 5)
        s.felt = {i: dict(k="tryk", skaal=True, tekst="Skål på samme tid", knap="SKÅL!") for i in a}
    def skaal_tik(s, nu):
        """Et forsøg slutter, når alle har trykket, eller tre sekunder efter det første tryk"""
        x = s.x
        if x["pause"]:
            if nu >= x["pause"]: s.skaal_klar(); s.skift("svar", 12)
            return
        if x["klar"]:                                           # først når alle har glasset klar, tælles der ned
            if nu >= s.frist or all(i in s.svar for i in s.aktive() if s.felt.get(i)): s.skaal_klar(); s.skift("svar", 12)
            return
        t = {i: s.tider[i] for i in s.svarene()}; alle = all(i in t for i in s.felt if i in s.sp)
        if not (t and (alle or nu - min(t.values()) > 3) or nu >= s.frist): return
        f = min(t.values(), default=0); d = max(t.values()) - f if t and alle else None
        x["sidste"] = dict(tid=round(d, 2) if d is not None else None, l=[dict(id=i, t=round(t[i] - f, 2) if i in t else None) for i in sorted(s.felt, key=lambda i: t.get(i, 9e12))])
        if d is not None: x["bedst"] = min(d, 99 if x["bedst"] is None else x["bedst"])
        if d is not None and d <= .5 or x["forsoeg"] >= 3: return s.luk()
        x["forsoeg"] += 1; x["pause"] = nu + 6; s.felt = {}; s.vent = {i: "Ikke helt. Vi prøver igen om lidt!" for i in s.sp}; s.skift("svar")
    # ---------- dyster på skærmen ----------
    def beg_skub(s):
        """Isflagen og curling. Alle sigter på telefonen, og så glider de af sted samtidig. Serveren regner turen ud, og fjernsynet viser den"""
        l = list(s.kan); random.shuffle(l); s.x = dict(variant=s.o["variant"], runde=0, r=9 if len(l) <= 8 else 7.5, R=100, l=l, lever=list(l), ude=[], pos={}, sum={i: 0 for i in l}, film=None, til=0); s.skub_sigt()
    def skub_sigt(s):
        x = s.x; x["runde"] += 1; x["lever"] = [i for i in x["lever"] if i in s.sp]; l = x["lever"]; n = len(l); x["film"] = None; x["til"] = 0; s.svar = {}
        if x["variant"] == "is":
            x["R"] = (100, 88, 77, 67, 58, 50, 43)[x["runde"] - 1]
            for m, i in enumerate(l):
                if i not in x["pos"]: v = m / n * math.tau; x["pos"][i] = [62 * math.cos(v), 62 * math.sin(v)]
                a, b = x["pos"][i]; d = math.hypot(a, b)
                if d > x["R"] - 4: x["pos"][i] = [a * (x["R"] - 4) / d, b * (x["R"] - 4) / d]        # isen smelter, men ingen falder i af den grund alene
            s.q.update(tekst="Skub de andre i vandet!", hvordan="Træk en pil på telefonen. Alle glider af sted på samme tid." if x["runde"] == 1 else "Isen smelter! Sidste mand på flagen vinder.")
        else:
            random.shuffle(l); b = min(24, 176 / max(1, n - 1)); x["pos"] = {i: [(m - (n - 1) / 2) * b, 86 if n < 9 or m % 2 else 70] for m, i in enumerate(l)}
            s.q.update(tekst="Ram midten af skiven!", hvordan=f"Skud {x['runde']} af 3. Midten giver 5, den røde ring 3 og den yderste 1.")
        s.felt = {i: dict(k="sigt", tekst="Træk i den retning, du vil glide", variant=x["variant"]) for i in l}; s.vent = {i: "Du faldt i vandet. Se op!" for i in s.sp if i not in l}; s.skift("svar", s.sek())
    def skub_koer(s):
        x = s.x; pos = {i: list(x["pos"][i]) for i in x["lever"] if i in s.sp}; fart = {i: [175 * v for v in s.svar.get(i) or (0, 0)] for i in pos}; f = {i: [] for i in pos}; ud, stoed, dt, r = {}, [], 1 / 60, x["r"]
        for n in range(60 * 7):
            if n % 3 == 0:
                for i, p in pos.items(): f[i] += [round(p[0], 1), round(p[1], 1)]
            inde = [i for i in pos if i not in ud]
            if not any(v[0] or v[1] for i, v in fart.items() if i in inde or n * dt - ud.get(i, 0) < .5): break
            for i in pos:
                v = fart[i]; q = math.hypot(*v)
                if q: k = max(0, q - 72 * dt) / q; v[0] *= k; v[1] *= k; pos[i][0] += v[0] * dt; pos[i][1] += v[1] * dt
            for m, i in enumerate(inde):
                for j in inde[m + 1:]:
                    a, b = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]; d = math.hypot(a, b)
                    if d >= 2 * r: continue
                    if not d: a, b, d = 1, 0, 1
                    a /= d; b /= d; o = (2 * r - d) / 2; pos[i][0] -= a * o; pos[i][1] -= b * o; pos[j][0] += a * o; pos[j][1] += b * o
                    q = (fart[i][0] - fart[j][0]) * a + (fart[i][1] - fart[j][1]) * b
                    if q > 0:
                        q *= .97; fart[i][0] -= q * a; fart[i][1] -= q * b; fart[j][0] += q * a; fart[j][1] += q * b
                        if q > 12: stoed.append([round(n * dt, 2), round(min(1, q / 170), 2)])
            for i in inde:
                a, b = pos[i]
                if (math.hypot(a, b) > x["R"] if x["variant"] == "is" else abs(a) > 104 or abs(b) > 104): ud[i] = round(n * dt, 2)
        x["pos"] = {i: p for i, p in pos.items() if i not in ud}; x["film"] = dict(f=f, ud=ud, stoed=stoed[:60]); tid = max(map(len, f.values()), default=0) / 40
        if x["variant"] == "is":
            for i in sorted(ud, key=ud.get): x["lever"].remove(i); x["ude"].append(i)
        else:
            g = {i: next((p for q, p in ((9, 5), (22, 3), (38, 1)) if math.hypot(a, b + 45) <= q), 0) for i, (a, b) in x["pos"].items()}; x["film"]["point"] = g
            for i, p in g.items(): x["sum"][i] = x["sum"].get(i, 0) + p
        s.felt = {}; s.vent = {i: "Se op! Nu glider I" for i in s.sp}; s.svar = {}; x["til"] = time.time() + tid + 3.6; s.skift("svar")
    def skub_tik(s, nu):
        x = s.x
        if x["til"]:
            if nu >= x["til"]:
                if len([i for i in x["lever"] if i in s.sp]) <= 1 or x["runde"] >= (7 if x["variant"] == "is" else 3): s.skub_faerdig()
                else: s.skub_sigt()
        elif nu >= s.frist or all(i in s.svar for i in s.aktive() if s.felt.get(i)): s.skub_koer()
    def slut_skub(s): s.skub_faerdig() if s.x["til"] else s.skub_koer()       # spillederen trykker videre
    def skub_faerdig(s):
        x = s.x
        if x["variant"] == "is":
            l = [i for i in sorted(x["lever"], key=lambda i: math.hypot(*x["pos"].get(i, (0, 0)))) + x["ude"][::-1] if i in s.sp]
            for n, i in enumerate(l): s.p(i, (12, 8, 5, 3)[n] if n < 4 else 1, "Du er isens konge!" if not n else f"Du blev nr. {n + 1}")
            s.q["tekst"] = "Isflagen"; return s.faerdig([dict(k="stor", v=f"{s.sp[l[0]]['navn']} vinder!"), dict(k="folk", l=[dict(id=i, under=f"nr. {n + 1}", top=not n) for n, i in enumerate(l)])] if l else [])
        l = sorted((i for i in x["l"] if i in s.sp), key=lambda i: -x["sum"][i]); s.q["tekst"] = "Toast-curling"; s.plads([(-x["sum"][i], i) for i in l], tekst=lambda v: f"Du ramte for {-v}")
        s.faerdig([dict(k="folk", l=[dict(id=i, under=f"{x['sum'][i]} i alt", top=x["sum"][i] == x["sum"][l[0]] > 0) for i in l])] if l else [])
    def beg_staa(s):
        """1, 2, 3, stå: løb, når toastmasteren kigger væk. Tidspunkterne lægges på forhånd, så skærmen kan skifte præcist"""
        t, skift = 0.0, []
        while t < 75: g = random.uniform(1.8, 4.6); skift.append([round(t, 2), round(t + g, 2)]); t += g + random.uniform(1.7, 2.9)       # han kigger væk fra a til b
        s.x = dict(start=time.time() + 5, skift=skift, pos={i: 0 for i in s.kan}, sidst={}, taget={i: 0 for i in s.kan}, fri={}, maal=[], slut=0); s.felt = {i: dict(k="staa", tekst="Løb!") for i in s.kan}
    def skridt(s, i, tider):
        x = s.x
        for t in sorted(tider):
            t -= x["start"]
            if t < 0 or i in x["maal"] or t < x["fri"].get(i, 0) or t - x["sidst"].get(i, -1) < .065: continue
            x["sidst"][i] = t
            if any(a <= t <= b + .4 for a, b in x["skift"]): x["pos"][i] += 1
            else: x["pos"][i] = max(0, x["pos"][i] - 25); x["taget"][i] += 1; x["fri"][i] = next((a for a, _ in x["skift"] if a > t), t + 2)      # taget: tilbage, og stå til han kigger væk igen
            if x["pos"][i] >= MAAL: x["maal"].append(i)
    def staa_tik(s, nu):
        x = s.x; med = [i for i in x["pos"] if i in s.sp]
        if not x["slut"] and (nu > x["start"] + 65 or sum(i in s.sp for i in x["maal"]) >= min(3, max(1, len(med) - 1))): x["slut"] = nu + 2.5
        if x["slut"] and nu > x["slut"]: s.luk()
    def slut_staa(s):
        x = s.x; m = [i for i in x["maal"] if i in s.sp]; l = m + sorted((i for i in x["pos"] if i in s.sp and i not in m), key=lambda i: -x["pos"][i]); s.q["tekst"] = "1, 2, 3, stå!"
        for n, i in enumerate(l): s.p(i, (12, 8, 5, 3)[n] if n < 4 else 1, "Du kom først!" if not n and i in m else f"Du blev nr. {n + 1}")
        s.faerdig([dict(k="folk", l=[dict(id=i, under=("i mål" if i in m else f"{x['pos'][i] * 100 // MAAL} %") + (f" · taget {x['taget'][i]}" if x["taget"][i] else ""), top=not n) for n, i in enumerate(l)])])
    def beg_raab(s):
        """To hold råber på skift. Fjernsynet tæller ned, og telefonerne måler kun hos det hold, der råber"""
        s.felt = {i: dict(k="raab", stade="klar", tekst="Tænd mikrofonen") for i in s.kan}; s.to_hold(); s.x.update(tur=-1, start=0, maalt={}, mik=[])
    def raab_tur(s):
        """Næste hold, der har mindst én mikrofon. Er der ikke flere, er opgaven slut"""
        x = s.x; x["tur"] += 1
        while x["tur"] < 2 and not any(i in x["mik"] and i in s.sp for i in x["hold"][x["tur"]]): x["tur"] += 1
        if x["tur"] > 1: return s.luk()
        h = ("Guld", "Koral")[x["tur"]]; x["start"] = time.time() + 6; paa = [i for i in x["hold"][x["tur"]] if i in s.sp]
        s.felt = {i: dict(k="raab", stade="raab", tekst="Jeres tur! Råb med på nedtællingen", note=f"Hold {h}") for i in paa if i in x["mik"]}
        s.vent = {i: "Råb med! De andres telefoner måler" if i in paa else f"Hys! Hold {h} råber nu" for i in s.sp}; s.q.update(tekst=f"Hold {h}: Råb nedtællingen!", hvordan="Jo højere I råber, jo højere flyver raketten."); s.skift("svar")
    def raab_tik(s, nu):
        x = s.x
        if x["tur"] < 0:
            if nu >= s.frist or all(i in s.svar for i in s.aktive() if s.felt.get(i)): x["mik"] = [i for i, v in s.svar.items() if v]; s.svar = {}; s.raab_tur()
        elif nu > x["start"] + RAAB + 2: s.raab_tur()
    def raab_styrke(s, h):
        """Holdets gennemsnit af hver telefons højeste halvdel"""
        l = [sorted(s.x["maalt"][i])[len(s.x["maalt"][i]) // 2:] for i in s.x["hold"][h] if s.x["maalt"].get(i)]; return round(sum(sum(v) / len(v) for v in l) / len(l), 1) if l else None
    def raab_vis(s):
        x = s.x; h = x["tur"]; nye = [x["maalt"][i][-1] for i in x["hold"][h] if x["maalt"].get(i)] if h >= 0 else []
        return dict(tur=h, niveau=round(sum(nye) / len(nye), 1) if nye else 0, styrke=[s.raab_styrke(0), s.raab_styrke(1)])
    def slut_raab(s):
        x = s.x; st = [s.raab_styrke(0), s.raab_styrke(1)]; s.q["tekst"] = "Hvem råbte højest?"
        if st == [None, None]: return s.faerdig([dict(k="tekst", v="Der kom ingen målinger. Var mikrofonerne tændt?")])
        v = 0 if (st[0] or 0) >= (st[1] or 0) else 1; tal = lambda t: "ikke målt" if t is None else f"{t:.0f}"
        for n, h in enumerate(x["hold"]): [s.p(i, 8 if n == v else 2, "Jeres hold vandt!" if n == v else "De andre råbte højere.") for i in h]
        s.faerdig([dict(k="stor", v=f"Hold {('Guld', 'Koral')[v]} vinder!"), dict(k="tekst", v=f"Guld: {tal(st[0])} · Koral: {tal(st[1])}"), dict(k="folk", l=[dict(id=i, under="", top=True) for i in x["hold"][v]])])
    def beg_orden(s):
        l = list(s.kan); random.shuffle(l); n = len(l); s.x = dict(l=l, tryk=[])
        kol = {4: 2, 6: 3, 8: 4, 9: 3, 10: 5, 12: 4, 14: 7, 15: 5, 16: 4}.get(n, n); s.x["kol"] = kol
        s.felt = {i: dict(k="orden", slags=s.o["slags"], nr=nr, antal=n, kol=kol, raek=n // kol, tekst=s.q["tekst"]) for nr, i in enumerate(l)}
    def beg_delt(s):
        l = list(s.kan); random.shuffle(l); sp = s.raa["spor"]; s.q["valg"] = []
        s.felt = {i: dict(k="valg", tekst=s.q["tekst"], valg=s.raa["valg"], note="Din ledetråd: " + sp[n % len(sp)]) for n, i in enumerate(l)}
    def beg_mission(s):
        i = s.vaelg(s.kan, 1, s.fokus_antal)[0]; s.mission = dict(i=i, m=random.choice(s.o["missioner"]))
        s.felt = {j: dict(k="knap", tekst="Din mission: " + s.mission["m"] if j == i else "Du har ingen mission. Hold øje med de andre", knap="Forstået") for j in s.kan}
    def beg_mission2(s):
        if not s.mission or s.mission["i"] not in s.sp: return s.naeste()
        s.felt = {i: dict(k="folk", tekst=s.q["tekst"], ids=list(s.sp)) for i in s.sp}
        s.felt[s.mission["i"]] = dict(k="valg", tekst="Lykkedes din mission? " + s.mission["m"], valg=["Ja", "Nej"])
    def beg_tal(s):
        f = s.q["fokus"]; s.felt = {i: dict(k="tal", tekst=s.q["tekst"], enhed="", note="Slå det rigtige tal op, og skriv det" if i == f else "Skriv dit bedste gæt") for i in s.sp}

    # ---------- fiktive spillere til test ----------
    def saet_test(s, antal, fotos):
        if s.fase != "lobby": raise Fejl("Testspillere kan kun ændres, før spillet starter.")
        for i in [i for i, p in s.sp.items() if p.get("test")]: s.billeder.pop(s.sp[i]["foto"], None); del s.sp[i]
        for n, navn in enumerate(TESTNAVNE[:max(0, min(antal, MAKS_SPILLERE - len(s.sp)))]):
            foto = s.gem_foto(dict(foto=fotos[n])) if n < len(fotos) else ""
            s.sp["p" + secrets.token_hex(4)] = dict(navn=navn, pas="", set=time.time(), foto=foto, point=0, raket=0, sidst=None, tal={}, test=True, klar=(0, 0), hem={random.randrange(len(HEMMELIGE)): TESTHEM[n % len(TESTHEM)]})
    def test_svar(s):
        nu = time.time()
        for i, p in list(s.sp.items()):
            if not p.get("test"): continue
            p["set"] = nu; s.test_emoji(i, p, nu)
            if s.fase not in ("svar", "stem", "affyr"): continue
            if p["klar"][0] != s.trin: p["klar"] = (s.trin, nu + (random.uniform(7, 22) if s.fase == "svar" and s.q["type"] == "live" else random.uniform(1.5, 7)))      # i Tegn og gæt skal stregen først ligne noget
            if s.fase == "svar" and s.felt.get(i) and s.felt[i]["k"] == "pump":
                h = 0 if i in s.x["hold"][0] else 1
                if nu > s.x["start"] and s.x["luft"][h] < 78: s.pump(i, random.randint(0, 2))
                continue
            if s.fase == "svar" and s.felt.get(i) and s.felt[i]["k"] == "staa":
                t = nu - s.x["start"]; groen = any(a + .5 <= t <= b for a, b in s.x["skift"])
                if groen or random.random() < .012: s.skridt(i, [nu - .08 * j for j in range(random.randint(0, 3))])
                continue
            if s.fase == "svar" and s.felt.get(i) and s.felt[i]["k"] == "raab" and s.x["tur"] >= 0:
                if 0 <= nu - s.x["start"] <= RAAB: s.x["maalt"].setdefault(i, []).append(random.uniform(30, 90))
                continue
            if nu < (0 if s.fase == "svar" and s.felt.get(i, {}).get("k") == "tryk" and s.svar else p["klar"][1]) or i in (s.svar if s.fase == "svar" else s.stemmer) or not s.maa(i): continue
            if s.fase == "affyr": s.stemmer[i] = True; continue
            if s.fase == "stem": e = s.egne(i); s.stemmer[i] = random.choice([v for v in s.nu["valg"] if v["id"] not in e])["id"]; continue
            if s.felt[i]["k"] in ("tegn", "foto") and nu - s.tegner < 5 and s.frist - nu > 2: continue      # fjernsynet er ved at tegne
            if not p["raket"] and random.random() < .1: p["raket"] = s.nr
            v = s.testsvar(i, s.felt[i])
            if v is not None:
                s.svar[i] = v; s.tider[i] = nu; s.efter_svar(i)
                if s.q["type"] == "faelles" and len(s.tider) > 1: s.tider[i] = min(s.tider.values()) + random.uniform(.02, .42)
    def test_emoji(s, i, p, nu):
        """Testspillerne klapper og sender hjerter, når de ikke selv er i gang"""
        optaget = s.fase == "affyr" or s.fase == "svar" and s.maa(i) and i not in s.svar or not p["foto"]
        n = max(1, sum(bool(x.get("test")) for x in s.sp.values()) / 5); snit = (6 if s.fase in ("vis", "afsloer", "resultat", "slut") else 13) * n
        if "emo" not in p or optaget: p["emo"] = max(p.get("emo", 0), nu + random.uniform(.5, snit)); return
        if nu < p["emo"]: return
        p["emo"] = nu + random.uniform(.5, 1.5) * snit; e = random.choices(EMOJIER, (9, 2, 4, 2, 3, 2, 3, 1))[0]
        for _ in range(random.choice((1, 1, 2, 3))): s.emotal += 1; s.emojier.append((s.emotal, e, i, nu))
        s.emojier = s.emojier[-60:]
    def test_ekstra(s):
        nu = time.time(); p = s.sp.get(s.ond)
        if p and p.get("test") and nu > p["ondfra"] + 3:
            l = [j for j in s.sp if j not in (s.ond, s.offer)]
            if l: s.saboter(s.ond, random.choice(list(SABOTAGE)), random.choice(l))
        if s.fase == "foer" and s.q.get("vaed"):
            for i, p in s.sp.items():
                if p.get("test") and i not in s.vaed and random.random() < .05: s.vaed[i] = random.choice(list(s.sp))
    def testjob(s):
        """De billeder, testspillerne mangler. Fjernsynet laver dem i testspillere.js og sender dem tilbage"""
        ud = []; nummer = lambda i: TESTNAVNE.index(s.sp[i]["navn"]) if s.sp[i].get("test") and s.sp[i]["navn"] in TESTNAVNE else sum(map(ord, i)) % 14
        for i, p in s.sp.items():
            if not p.get("test"): continue
            if not p["foto"]: ud.append(dict(id="selfie-" + i, i=i, k="selfie", n=nummer(i)))
            u = s.felt.get(i) if s.fase == "svar" else None; nu = time.time(); n = max(1, sum(bool(x.get("test")) for x in s.sp.values()) / 5)
            if "fest" not in p: p["fest"] = nu + random.uniform(12, 90) * n
            if p["foto"] and nu > p["fest"] and s.fase != "affyr" and (not u or i in s.svar): ud.append(dict(id=f"fest-{i}-{int(p['fest'])}", i=i, k="fest", n=nummer(i), med=[nummer(random.choice([j for j in s.sp if j != i] or [i]))]))
            if not u or u["k"] not in ("tegn", "foto") or i in s.svar: continue
            med = next((g for g in s.x.get("par", ()) if i in g), ()) if isinstance(s.x, dict) else ()
            j = dict(id=f"{s.trin}-{i}", i=i, k=u["k"], n=nummer(i), nr=s.q["nr"], rest=round(max(1, s.frist - time.time()), 1), med=[nummer(m) for m in med if m != i and m in s.sp])
            f = s.q.get("fokus"); j.update({a: u[a] for a in ("tekst", "bund", "skabelon", "blind", "live", "sort", "side") if u.get(a)}, navn=s.sp[f]["navn"] if f in s.sp else "")
            j["tekst"] = s.q["tekst"] if s.q["nr"] == "17" else u["tekst"]; ud.append(j)
        return ud
    def tag_testsvar(s, d):
        i = d.get("i"); p = s.sp.get(i) if isinstance(i, str) else None
        if not p or not p.get("test"): return False
        if d.get("job") == "selfie-" + i:
            if not p["foto"]: p["foto"] = s.gem_foto(d)
            return True
        if str(d.get("job")).startswith("fest-" + i):
            if time.time() < p.get("fest", 0): return False
            p["fest"] = time.time() + random.uniform(40, 120) * max(1, sum(bool(x.get("test")) for x in s.sp.values()) / 5); s.gem_fest(i, d); return True
        u = s.felt.get(i)
        if s.fase != "svar" or d.get("job") != f"{s.trin}-{i}" or not u or u["k"] not in ("tegn", "foto") or i in s.svar: return False
        ny = s.gem_foto(d)
        if u.get("live") or u.get("blind"): s.billeder.pop(s.live.get(i), None); s.live[i] = ny
        if d.get("skitse"): return True
        if not p["raket"] and random.random() < .1: p["raket"] = s.nr
        s.svar[i] = ny; s.tider[i] = time.time(); s.efter_svar(i); s.tik(); return True
    def testsvar(s, i, u):
        k = u["k"]; R = random
        if k in ("tegn", "foto"):
            b = s.billeder.get(s.sp[i]["foto"])
            if not b: return None
            n = secrets.token_hex(12); s.billeder[n] = b
            if u.get("live") or u.get("blind"): s.live[i] = n
            return n
        if k == "lyd": n = secrets.token_hex(12); s.lyde[n] = testlyd(R.randint(200, 700)); return n
        if k == "skriv": return "".join(R.sample("🎉🥴🍕💸😴🏖️🐶🚲💔🎸🏠✈️🤒🍾👶🎓".replace("\ufe0f", ""), 5)) if u.get("emoji") else R.choice(TREORD) if s.q["nr"] == "38" else R.choice(TESTSVAR)
        if k == "liste": return [R.choice(TESTSVAR) for _ in u["felter"]]
        if k == "tal": return R.randint(20, 900)
        if k == "valg": return s.x["ord"] if s.q["type"] == "live" and s.x.get("ord") in u["valg"] and R.random() < .65 else R.choice(u["valg"])
        if k == "folk": return R.choice(u["ids"])
        if k == "ja": return dict(ja=R.random() < .5, antal=R.randint(0, u["antal"]))
        if k == "rang": return R.sample(u["ids"], len(u["ids"]))
        if k == "flere": return [R.choice(u["valg"]) for _ in u["spoerg"]]
        if k == "maal" and u["spil"] == "lunte":           # testspillerne lader også gnisten løbe, så fjernsynet kan prøves
            t0, v = s.x["bot"].setdefault(i, (time.time(), min(u["laengde"], u["laengde"] * R.uniform(.6, 1.06)))); g = time.time() - t0; s.x["lunte"][i] = round(min(1, g / u["laengde"]), 3)
            return None if g < v else 0 if v >= u["laengde"] else round(v, 2)
        if k == "maal": return round(R.uniform(7, 13) if u["spil"] == "blind" else R.uniform(5, 60), 1)
        if k in ("knap", "raab"): return True
        if k == "sigt":
            a, b = s.x["pos"].get(i, (0, 0)); maal = [s.x["pos"][j] for j in s.x["lever"] if j != i and j in s.x["pos"]] or [(0, 0)]; c, d = R.choice(maal) if s.x["variant"] == "is" else (R.uniform(-12, 12), R.uniform(-60, -30)); q = math.hypot(c - a, d - b) or 1; m = R.uniform(.45, .8) if s.x["variant"] == "is" else math.sqrt(144 * q) / 175
            return [(c - a) / q * min(1, m), (d - b) / q * min(1, m)]
        if k == "tryk":
            if s.q["type"] == "faelles": return True if time.time() >= s.x["start"] and (s.svar or all(p.get("test") or p["set"] < time.time() - 20 for p in s.sp.values())) else None
            return True if time.time() - s.x["start"] > s.x["slag"][11] + .2 else None
        if k == "bombe":
            b = next((b for b in s.x["bomber"] if b["i"] == i), None); kode = s.x["kode"].get(i)
            if b and time.time() - b["sendt"] > (R.uniform(3, 9) if s.x["variant"] == "graadig" else R.uniform(1, 3)):
                if kode and not kode["loest"]: kode["loest"] = True
                kan = [j for j in s.x["lever"] if j != i and not s.har_bombe(j)]
                if kan: s.send_bombe(i, R.choice(kan))
            return None
        if k == "orden":
            n = len(s.x["tryk"])
            return True if s.x["l"][n:n + 1] == [i] else None

    # ---------- uret ----------
    def tik(s):
        """Går selv videre, når alle har svaret, eller tiden er gået"""
        if s.midnat_tik(): return
        s.test_svar(); s.test_ekstra(); nu = time.time()
        if s.fase == "foer":
            if nu >= s.frist: s.gaa_i_gang()
            return
        if s.fase == "afsloer":
            if nu >= s.frist: s.naeste_omg()
            return
        if s.fase == "vis":
            if nu >= s.frist: s.aabn_stem()
            return
        if s.fase not in ("svar", "stem", "affyr"): return
        if s.fase == "svar":
            t = s.q["type"]
            if t == "bombe":
                return s.bombe_tik(nu)
            if t == "faelles": return s.skaal_tik(nu)
            if t in ("raab", "skub", "staa"): return getattr(s, t + "_tik")(nu)
            if t == "live" and s.x["pause"]:
                if nu >= s.x["pause"]: s.live_ny(); s.skift("svar", s.sek())
                return
            if t == "ballon":
                dt = nu - s.x["sidst"]; s.x["sidst"] = nu; s.x["luft"] = [v if s.x["taber"] == h else max(0, v - 2.2 * dt) for h, v in enumerate(s.x["luft"])]      # den siver lidt
                if s.x["taber"] is not None and nu > s.x["bang"] + 2: return s.luk()       # braget skal nå at blive set
            if t == "klokke" and nu - s.x["start"] > s.x["slag"][11] + 6: return s.luk()
        givet = s.svar if s.fase == "svar" else s.stemmer
        a = [i for i in s.aktive() if s.maa(i)]; alle = bool(a) and all(i in givet for i in a)
        if s.fase == "svar" and s.q["type"] == "ballon": alle = False
        if s.fase == "svar" and s.q["type"] == "live" and s.svar and all(i in givet for i in a if i != s.q["fokus"]): alle = True
        if alle and s.fase == "affyr": s.frist = min(s.frist, nu + 20 + .9 * len(s.bidrag)) if not s.x.get("sidste") else s.frist; s.x["sidste"] = True; alle = False      # plads til de sidste raketter og finalen
        if alle or nu >= s.frist: s.luk()
    def egne(s, i):
        """Spillerens egne bidrag i en afstemning om det bedste. Dem kan man ikke stemme på, heller ikke når man er på hold om dem"""
        if not s.nu or not s.nu.get("bedst"): return []
        g = s.x.get("af"); g = g if isinstance(g, dict) else {}
        return [b["id"] for b in s.bidrag if b["af"] == i or i in g.get(b["id"], ())]
    def maa(s, i):
        """Må spilleren gøre noget lige nu?"""
        if s.fase == "affyr": return any(b["af"] == i for b in s.bidrag)
        if s.fase == "stem": e = s.egne(i); return i not in s.nu.get("uden", ()) and any(v["id"] not in e for v in s.nu["valg"])
        return bool(s.felt.get(i))
    def luk(s):
        if s.fase == "svar": getattr(s, "slut_" + s.q["type"])()
        elif s.fase == "stem": s.slut_omg()
        elif s.fase == "affyr":
            for i in s.sp: s.p(i, 5 if s.stemmer.get(i) else 0, "Sikke en raket!" if s.stemmer.get(i) else "Raketten blev på jorden.")
            s.faerdig([dict(k="tekst", v="Sikke et fyrværkeri!"), dict(k="bidrag", l=[dict(v=b["v"], t="foto", af=b["af"]) for b in s.bidrag])])

    # ---------- afstemninger og gæt ----------
    def lav_bidrag(s):
        """Tilfældige id'er og rækkefølge, så telefonen ikke røber, hvem der står bag"""
        t = dict(tegn="foto", foto="foto", skriv="tekst", lyd="lyd").get(s.o.get("ind"), "tekst")
        s.bidrag = [dict(id=secrets.token_hex(4), af=i, v=v, t=t) for i, v in s.svar.items() if i in s.sp]; random.shuffle(s.bidrag)
        return s.bidrag
    def afstem(s, titel=None):
        s.omg.append(dict(bedst=True, titel=titel or ("Hvilken lyd er bedst?" if s.o.get("ind") == "lyd" else "Hvad er bedst?"), vis=None, valg=[dict(id=b["id"], v=b["v"], t=b["t"], foer=s.sp[b["af"]]["foto"] if s.o.get("foer") and b["af"] in s.sp else "") for b in s.bidrag], facit=None, sek=TID["stem"] + (5 * len(s.bidrag) if s.o.get("ind") == "lyd" else 0)))
        s.naeste_omg()
    def naeste_omg(s):
        if s.q["type"] == "hoved": return s.naeste_dilemma()
        if not s.omg: return s.resultat()
        s.nu = s.omg.pop(0); s.stemmer, s.tider = {}, {}
        if s.nu.get("bedst") and s.o.get("ind") in ("tegn", "foto"):        # tegninger og fotos vises én ad gangen i stort, før der stemmes
            n = len(s.nu["valg"]); s.nu["per"] = max(4, min(6, 45 / n)) if s.o["ind"] == "tegn" else max(2.8, min(4.5, 34 / n)); return s.skift("vis", n * s.nu["per"])
        s.aabn_stem()
    def aabn_stem(s): s.nu["fra"] = time.time(); s.skift("stem", s.nu["sek"])
    def slut_omg(s):
        n = s.nu; st = {i: v for i, v in s.stemmer.items() if i in s.sp}; n["stemmer"] = st; s.log.append(n)
        if n["facit"] is None: return s.naeste_omg()
        rigtige = sorted((i for i, v in st.items() if v == n["facit"]), key=lambda i: s.tider.get(i, 0)); n["rigtige"] = rigtige
        for nr, i in enumerate(rigtige): s.p(i, max(4, 10 - 2 * nr) if n.get("fart") else n["point"], "Godt gættet!"); s.tael(i, "ramt", 1)
        for i in st:
            if i not in rigtige: s.p(i, 0, "Der tog du fejl.")
        af = n.get("af")
        if af in s.sp:
            if n.get("hjaelp"): s.p(af, min(10, 3 * len(rigtige)), f"{len(rigtige)} gættede din")
            else: s.p(af, min(6, 2 * (len(st) - len(rigtige))), "Du snød dem godt!" if len(rigtige) < len(st) else "Du blev gennemskuet.")
        s.skift("afsloer", 6)
    def p(s, i, plus, tekst):
        if i in s.sp: a, b = s.pl.get(i, (0, "")); s.pl[i] = (a + plus, tekst if plus or not a else b)
    def resultat(s):
        """Efter afstemninger og gæt"""
        bl = []; st = next((n for n in s.log if n.get("bedst")), None); gaet = [n for n in s.log if n["facit"] is not None]
        if gaet:
            alle = {}
            for n in gaet:
                for i in n["rigtige"]: alle[i] = alle.get(i, 0) + 1
            if alle: bl += [dict(k="tekst", v="De bedste gæt"), dict(k="folk", l=[dict(id=i, under=f"{c} rigtig{'e' if c != 1 else ''}", top=c == max(alle.values())) for i, c in sorted(alle.items(), key=lambda x: -x[1])[:5]])]
            else: bl.append(dict(k="tekst", v="Ingen gættede rigtigt!"))
        if st:
            tal = {b["id"]: 0 for b in s.bidrag}
            for v in st["stemmer"].values():
                if v in tal: tal[v] += 1
            top = max(tal.values(), default=0); ialt = sum(tal.values()); grp = s.x.get("af", {}); paa = set()
            for b in s.bidrag:
                n = tal[b["id"]]
                for i in grp.get(b["id"], [b["af"]]):
                    paa.add(i); s.tael(i, dict(tegn="tegn", foto="foto").get(s.o.get("ind"), "skriv"), n); s.p(i, 2 + (round(15 * n / ialt) if ialt else 0), "1 stemme" if n == 1 else f"{n} stemmer")
            for i, v in st["stemmer"].items():
                if i not in paa: ok = top and tal.get(v) == top; s.p(i, 5 if ok else 0, "Du satsede på vinderen!" if ok else "Du satsede ikke på vinderen.")
            bl.insert(0, dict(k="bidrag", l=[dict(v=b["v"], t=b["t"], af=b["af"], navne=s.navne(grp[b["id"]]) if b["id"] in grp else "", foer=s.sp[b["af"]]["foto"] if s.o.get("foer") and b["af"] in s.sp else "", n=tal[b["id"]], top=bool(top and tal[b["id"]] == top)) for b in sorted(s.bidrag, key=lambda b: -tal[b["id"]])]))
        if s.q["type"] == "tur" and st:
            v = [s.sp[b["af"]]["navn"] for b in s.bidrag if top and tal[b["id"]] == top and b["af"] in s.sp]
            bl.insert(0, dict(k="stor", v=f"{v[0]} vinder stafetten!" if len(v) == 1 else "Delt sejr: " + " og ".join(v) if v else "Ingen stemte"))
        s.faerdig(bl)
    def faerdig(s, blokke):
        foerer = s.stilling()[0]["id"] if s.sp and s.nr > 1 else ""; bedst = max((x for x, _ in s.pl.values()), default=0); vinder = [i for i, (x, _) in s.pl.items() if x == bedst and i in s.sp] if bedst >= 5 else []
        for i, p in s.sp.items():
            plus, tekst = s.pl.get(i, (0, "Ingen point denne gang.")); raket = p["raket"] == s.nr
            if raket: plus *= 2
            p["point"] += plus; p["sidst"] = dict(plus=plus, tekst=tekst, raket=raket)
        s.res = dict(blokke=blokke, vinder=vinder if len(vinder) <= 2 and len(s.pl) > 2 else []); s.husk(blokke); s.res["kom"] = s.kommentar(foerer); s.res["vaed"] = s.efter_runden(); s.skift("resultat"); s.tael_runden()
    def tael_runden(s):
        """Kun antal, og kun rigtige spillere i rigtige spil. Den samme spiller tælles én gang, selv om I spiller igen"""
        if s.proeve: return
        rigtige = [p for p in s.sp.values() if not p.get("test")]; nye = [p for p in rigtige if not p.get("talt")]
        if not rigtige: return
        for p in nye: p["talt"] = True
        tael_op(runder=1, spillere=len(nye), spil=0 if s.talt else 1); s.talt = True
    def tael(s, i, hvad, n):
        if i in s.sp: t = s.sp[i]["tal"]; t[hvad] = t.get(hvad, 0) + n
    def personvalg(s, facit, kan):
        l = [i for i in kan if i in s.sp and i != facit]; random.shuffle(l); l = l[:7] + [facit]
        return [dict(id=i, v=s.sp[i]["navn"], t="person") for i in sorted(l, key=lambda i: s.sp[i]["navn"])]
    def plads(s, raekke, point=(10, 7, 5, 3), tekst=lambda v: ""):
        """raekke: [(værdi, spiller)] med den bedste først. Ens værdier får samme point"""
        for v, i in raekke: nr = next(n for n, x in enumerate(raekke) if x[0] == v); s.p(i, point[nr] if nr < len(point) else 1, tekst(v) or f"Nr. {nr + 1}")

    # ---------- opgavernes slutning ----------
    def slut_bidrag(s):
        if len(s.lav_bidrag()) >= 2: return s.afstem()
        for b in s.bidrag: s.p(b["af"], 5, "Du var den eneste. Det belønnes.")
        s.faerdig([dict(k="bidrag", l=[dict(v=b["v"], t=b["t"], af=b["af"]) for b in s.bidrag])] if s.bidrag else [dict(k="tekst", v="Der kom ikke noget ind denne gang.")])
    def slut_gaetejer(s):
        s.lav_bidrag(); ejere = [b["af"] for b in s.bidrag]
        if len(ejere) < 2: return s.slut_bidrag()
        for b in s.bidrag[:4]:
            s.omg.append(dict(titel=dict(tegn="Hvem har tegnet det?", foto="Hvis billede er det?", lyd="Hvem er det?").get(s.o["ind"], "Hvem har skrevet det?"), vis=dict(t=b["t"], v=b["v"]), valg=s.personvalg(b["af"], ejere), facit=b["af"], uden=[b["af"]], af=b["af"], point=5, sek=25))
        if s.q["nr"] == "18": s.omg.append(dict(bedst=True, titel="Hvilket billede er bedst?", vis=None, valg=[dict(id=b["id"], v=b["v"], t="foto") for b in s.bidrag], facit=None, sek=TID["stem"]))
        s.naeste_omg()
    def slut_finale(s):
        if not s.lav_bidrag(): return s.faerdig([dict(k="tekst", v="Der kom ingen raketter.")])
        s.skift("klar")                       # raketterne venter, til spillederen åbner for affyring
    def slut_tur(s):
        x = s.x; i = x["raekke"][x["n"]]; v = s.svar.get(i)
        if v and s.o["ind"] == "tegn": s.bidrag.append(dict(id=secrets.token_hex(4), af=i, v=dict(foer=x["dele"][-1] if x["dele"] else "", nu=v, navn=s.sp[i]["navn"] if i in s.sp else ""), t="trin"))
        elif v: s.p(i, 6, "Flot samarbejde!")
        if v: x["dele"].append(v)
        x["n"] += 1
        while x["n"] < len(x["raekke"]) and x["raekke"][x["n"]] not in s.sp: x["n"] += 1
        if x["n"] < len(x["raekke"]): s.tur_ui(); return s.skift("svar", s.sek())
        s.bidrag = [b for b in s.bidrag if b["af"] in s.sp]
        if len(s.bidrag) >= 2: return s.afstem("Hvem tegnede det bedste stykke?")       # hvert stykke bedømmes for sig, så der er en vinder
        for b in s.bidrag: s.p(b["af"], 5, "Du var den eneste. Det belønnes.")
        if s.o["ind"] == "tegn": bl = [dict(k="billede", v=x["dele"][-1])] if x["dele"] else []
        else: bl = [dict(k="tale", v=" ".join(d if d[-1:] in ".!?" else d + "." for d in x["dele"]))]
        s.faerdig(bl or [dict(k="tekst", v="Der kom ikke noget ind denne gang.")])
    def slut_halv(s):
        s.x["af"] = {}
        for a, b in s.x["par"]:
            if s.svar.get(a) and s.svar.get(b): k = secrets.token_hex(4); s.bidrag.append(dict(id=k, af=a, v=[s.svar[a], s.svar[b]], t="halv")); s.x["af"][k] = [a, b]
        s.hold_stem()
    def hold_stem(s):
        if len(s.bidrag) >= 2: return s.afstem()
        for b in s.bidrag: [s.p(i, 6, "Flot samarbejde!") for i in s.x["af"][b["id"]]]
        s.faerdig([dict(k="bidrag", l=[dict(v=b["v"], t=b["t"], af=b["af"], navne=s.navne(s.x["af"][b["id"]])) for b in s.bidrag])] if s.bidrag else [dict(k="tekst", v="Ingen nåede det.")])
    def slut_hold(s):
        s.x["af"] = {}
        for g in s.x["par"]:
            if s.svar.get(g[0]): k = secrets.token_hex(4); s.bidrag.append(dict(id=k, af=g[0], v=s.svar[g[0]], t="foto")); s.x["af"][k] = g
        s.hold_stem()
    def slut_ven(s):
        l = sorted((g for g in s.x["par"] if s.svar.get(g[0])), key=lambda g: s.tider[g[0]])
        for nr, g in enumerate(l): [s.p(i, max(4, 10 - 2 * nr), "I var først!" if not nr else f"I blev nr. {nr + 1}") for i in g]
        s.faerdig([dict(k="bidrag", l=[dict(v=s.svar[g[0]], t="foto", af=g[0], navne=s.navne(g), top=not nr) for nr, g in enumerate(l)])] if l else [dict(k="tekst", v="Ingen fandt hinanden.")])
    def slut_zoom(s):
        f = s.q["fokus"]; v = s.svar.get(f)
        if s.x["skridt"] == 1 and v:
            s.x = dict(skridt=2, foto=v); s.svar = {}; s.felt = {f: dict(k="liste", tekst="Hvad er det på billedet?", felter=["Det rigtige svar", "Et forkert svar", "Et forkert svar mere"])}; return s.skift("svar", 60)
        if not v or len({norm(x) for x in v}) < 3: s.p(f, 0, "Der manglede noget."); return s.faerdig([dict(k="tekst", v="Der kom ingen gåde denne gang.")])
        valg = [dict(id=str(n), v=x, t="tekst") for n, x in enumerate(v)]; random.shuffle(valg)
        s.omg = [dict(titel="Hvad er det?", vis=dict(t="zoom", v=s.x["foto"]), valg=valg, facit="0", uden=[f], af=f, fart=True, sek=28)]; s.naeste_omg()
    def slut_halve(s): s.naeste_omg() if s.omg else s.faerdig([])
    def slut_tal2027(s):
        l = [i for i in s.x["cifre"] if s.svar.get(i)]
        if not l: return s.faerdig([dict(k="tekst", v="Der kom ingen tal.")])
        s.x["billeder"] = [(i, s.svar[i]) for i in l]
        s.omg = [dict(stjerner=True, titel="Hvor godt ligner det 2027?", vis=dict(t="raekke", v=[v for _, v in s.x["billeder"]]), valg=[dict(id=str(n), v="⭐" * n, t="tekst") for n in range(1, 6)], facit=None, uden=[], sek=30)]
        s.resultat = s.res_tal2027; s.naeste_omg()
    def res_tal2027(s):
        del s.resultat; v = [int(x) for x in s.log[-1]["stemmer"].values()]; snit = sum(v) / len(v) if v else 0
        for i, _ in s.x["billeder"]: s.p(i, round(snit * 2), f"{snit:.1f} stjerner".replace(".", ","))
        for i in s.log[-1]["stemmer"]: s.p(i, 2, s.pl.get(i, (0, "Tak for bedømmelsen!"))[1])
        s.faerdig([dict(k="bidrag", l=[dict(v=v, t="foto", af=i) for i, v in s.x["billeder"]]), dict(k="stor", v=f"{snit:.1f} ⭐".replace(".", ","))])
    def svarene(s): return {i: v for i, v in s.svar.items() if i in s.sp}
    def slut_peg(s):
        svar, tal = s.svarene(), {}
        for v in svar.values():
            if v in s.sp: tal[v] = tal.get(v, 0) + 1
        top = max(tal.values(), default=0); vindere = [i for i in tal if tal[i] == top] if top > 1 else []
        if s.o.get("pokal"): s.pokal = random.choice(vindere or list(tal) or list(s.sp))
        for i, n in tal.items(): s.tael(i, "peget", n)
        for i in s.sp:
            ok = svar.get(i) in vindere
            if ok: s.tael(i, "ramt", 1)
            s.p(i, 10 if ok else 0, "Du er enig med flest!" if ok else "Du nåede det ikke." if i not in svar else "I var helt uenige." if not vindere else "De andre så det anderledes.")
        s.faerdig([dict(k="folk", l=[dict(id=i, under=f"{n} stemme{'r' if n != 1 else ''}", top=i in vindere) for i, n in sorted(tal.items(), key=lambda x: -x[1])])] if tal else [dict(k="tekst", v="Ingen nåede at pege.")])
    def slut_hoved(s):
        svar = s.svarene(); f = s.q["fokus"]; facit = svar.pop(f, None); ramt = [i for i, v in svar.items() if facit is not None and v == facit]
        for i in ramt: s.p(i, 3, "Godt gættet!"); s.tael(i, "ramt", 1); s.x["ramt"][i] = s.x["ramt"].get(i, 0) + 1
        s.p(f, min(3, len(ramt)), "Nogen kender dig!")
        s.nu = dict(titel=s.q["tekst"] if facit else f"{s.sp[f]['navn']} nåede ikke at svare" if f in s.sp else "Videre til det næste", vis=dict(t="person", v=f), valg=[dict(id=v, v=v, t="tekst") for v in s.q["valg"]], facit=facit, stemmer=svar, rigtige=ramt)
        s.skift("afsloer", 7)
    def valgblok(s, svar, valg, facit, uden=()): return dict(k="valg", l=[dict(v=v, ok=v == facit, hvem=[i for i in svar if i not in uden and svar[i] == v]) for v in valg])
    def slut_ja(s):
        svar = s.svarene(); antal = sum(v["ja"] for v in svar.values())
        for i in s.sp:
            fra = abs(svar[i]["antal"] - antal) if i in svar else 99
            if not fra: s.tael(i, "ramt", 1)
            s.p(i, 10 if not fra else 5 if fra == 1 else 0, "Præcis!" if not fra else "Kun én ved siden af." if fra == 1 else "Du nåede det ikke." if fra == 99 else "Langt fra!")
        s.faerdig([dict(k="stor", v=str(antal)), dict(k="tekst", v=f"af {len(svar)} svarede ja. Hvem mon det er?")])      # aldrig hvem, kun hvor mange
    def slut_loegn(s):
        l = list(s.svarene().items()); random.shuffle(l)
        for i, v in l[:4]:
            valg = [dict(id=str(n), v=x, t="tekst") for n, x in enumerate(v)]; random.shuffle(valg)
            s.omg.append(dict(titel=f"Hvad er {s.sp[i]['navn']}s løgn?", vis=dict(t="person", v=i), valg=valg, facit="2", uden=[i], af=i, point=5, sek=30))
        s.naeste_omg() if s.omg else s.faerdig([dict(k="tekst", v="Ingen turde lyve.")])
    def slut_rang(s):
        svar = s.svarene(); l = [i for i in s.x["l"] if i in s.sp]
        if not svar: return s.faerdig([dict(k="tekst", v="Ingen nåede det.")])
        snit = {i: sum(v.index(i) for v in svar.values()) / len(svar) for i in l}; orden = sorted(l, key=lambda i: snit[i])
        s.plads(sorted((round(sum(abs(v.index(i) - snit[i]) for i in l), 3), j) for j, v in svar.items()), tekst=lambda v: "Tættest på gruppen!" if v == 0 else "")
        s.faerdig([dict(k="tekst", v="Gruppens rækkefølge"), dict(k="folk", l=[dict(id=i, under=f"nr. {n + 1}", top=not n) for n, i in enumerate(orden)])])
    def slut_par(s):
        a, b = s.x["par"]; va, vb = s.svar.get(a), s.svar.get(b)
        if not va or not vb: return s.faerdig([dict(k="tekst", v="De to nåede ikke at svare.")])
        ens = [x == y for x, y in zip(va, vb)]; n = sum(ens)
        for i, v in s.svarene().items(): s.p(i, 3 * n if i in (a, b) else 10 if int(v) == n else 4 if abs(int(v) - n) == 1 else 0, f"Enige om {n} af 3")
        s.faerdig([dict(k="stor", v=f"{n} af 3"), dict(k="valg", l=[dict(v=q, ok=e, hvem=[x] if e else [x, y]) for q, e, x, y in zip(s.x["spoerg"], ens, va, vb)])])
    def slut_flest(s):
        svar = s.svarene()
        if len(svar) < 2: return s.faerdig([dict(k="tekst", v="Der kom for få tal.")])
        l = sorted(svar, key=lambda i: svar[i]); s.x = dict(l=l)
        for f, t in ((l[-1], "højest"), (l[0], "lavest")): s.omg.append(dict(titel=f"Hvem ligger {t}?", vis=None, valg=s.personvalg(f, l), facit=f, svar=f"{svar[f]} {s.o['enhed']}", point=5, sek=22))
        s.naeste_omg()
    def slut_aegte(s):
        s.lav_bidrag(); f = s.q["fokus"]; b = next((b for b in s.bidrag if b["af"] == f), None)
        if not b or len(s.bidrag) < 3: return s.afstem("Hvilket forsæt er bedst?") if len(s.bidrag) >= 2 else s.slut_bidrag()
        s.omg = [dict(titel=f"Hvilket forsæt er {s.sp[f]['navn']}s eget?", vis=None, valg=[dict(id=x["id"], v=x["v"], t="tekst", af=x["af"]) for x in s.bidrag], facit=b["id"], uden=[f], point=8, af=f, sek=35, snyd=True)]; s.naeste_omg()
    def slut_madlibs(s):
        ord_ = {}
        for i, l in s.x["d"].items():
            for n, v in zip(l, s.svar.get(i) or []): ord_[n] = v
            if s.svar.get(i): s.p(i, 6, "Tak for ordene!")
        t = re.sub(r"\{(\d+)\}", lambda m: ord_.get(int(m[1]), "kransekage"), s.o["tale"]); s.faerdig([dict(k="tale", v=t)])
    def slut_maal(s):
        o = s.o; sp = o["spil"]; svar = {i: v for i, v in s.svarene().items() if v is not None}
        vis = lambda v: (f"{v:.2f}" if sp in ("blind", "lunte") else f"{v:.1f}").replace(".", ",") + " " + ("s" if sp in ("blind", "lunte", "ryst", "taarn", "labyrint") else o["enhed"])
        if not svar: return s.faerdig([dict(k="tekst", v="Der kom ingen målinger.")])
        for i in s.sp:
            if i in s.svar and s.svar[i] is None: s.p(i, 0, "Din telefon kunne ikke måle.")
        if o.get("hold"):
            snit = [sum(svar.get(i, 0) for i in h) / max(1, len(h)) for h in s.x["hold"]]; v = snit.index(max(snit))
            for n, h in enumerate(s.x["hold"]): [s.p(i, 8 if n == v else 2, "Jeres hold vandt!" if n == v else "De andre råbte højere.") for i in h]
            return s.faerdig([dict(k="stor", v=f"Hold {('Guld', 'Koral')[v]} vinder!"), dict(k="folk", l=[dict(id=i, under=vis(svar.get(i, 0)), top=True) for i in s.x["hold"][v]])])
        r = sorted((abs(v - 10) if sp == "blind" else v if o.get("lav") else -v, i) for i, v in svar.items()); s.plads(r)
        for _, i in r: s.pl[i] = (0, "BANG! Du slap for sent.") if sp == "lunte" and not svar[i] else (s.pl[i][0], vis(svar[i]))
        s.faerdig([dict(k="folk", l=[dict(id=i, under=vis(svar[i]) if svar[i] or sp != "lunte" else "💥 BANG!", top=not n and bool(svar[i] or sp != "lunte")) for n, (_, i) in enumerate(r)])])
    def slut_nyn(s):
        for i, v in s.svarene().items():
            f = s.x["sang"][i]; valg = [f] + random.sample([x for x in s.o["sange"] if x != f], 3); random.shuffle(valg)
            s.omg.append(dict(titel="Hvilken sang er det?", vis=dict(t="lyd", v=v, i=i), valg=[dict(id=x, v=x, t="tekst") for x in valg], facit=f, uden=[i], af=i, hjaelp=True, fart=True, sek=30))
        s.naeste_omg() if s.omg else s.faerdig([dict(k="tekst", v="Ingen nynnede.")])
    def slut_klokke(s):
        m = s.x["start"] + s.x["slag"][11]; l = []
        for i in s.svarene():
            d = s.tider[i] - m
            if d < -.05: s.p(i, 0, "For tidligt! Klokken snød dig.")
            else: l.append((round(max(0, d), 2), i))
        l.sort(); s.plads(l, tekst=lambda v: f"{v:.2f} sekunder efter".replace(".", ","))
        s.faerdig([dict(k="folk", l=[dict(id=i, under=f"{v:.2f} s".replace(".", ","), top=not n) for n, (v, i) in enumerate(l)])] if l else [dict(k="tekst", v="Klokken snød jer alle sammen!")])
    def send_bombe(s, i, til):
        b = next((b for b in s.x["bomber"] if b["i"] == i), None); k = s.x["kode"].get(i)
        if not b or s.x["bang"]: return
        if k and not k["loest"]:
            if til == k["facit"]: k["loest"] = True
            else: s.ny_kode(i)
            return
        if time.time() - b["sendt"] < LAAS: return
        if til in s.x["lever"] and til in s.sp and til != i and not s.har_bombe(til): b.update(i=til, sendt=time.time()); s.ny_kode(til)
    def bombe_tik(s, nu):
        x = s.x; dt = nu - x["sidst"]; x["sidst"] = nu; x["lever"] = [i for i in x["lever"] if i in s.sp]
        for b in x["bomber"]:                                   # er en spiller smuttet, går bomben videre af sig selv
            if b["i"] not in s.sp and nu < x["spring"]: b.update(i=random.choice([i for i in x["lever"] if not s.har_bombe(i)] or x["lever"] or list(s.sp)), sendt=nu); s.ny_kode(b["i"])
        if x["variant"] == "graadig" and not x["bang"]:
            for b in x["bomber"]: x["point"][b["i"]] = min(20, x["point"].get(b["i"], 0) + dt)
        if nu < x["spring"]: return
        if not x["bang"]: x["bang"] = [b["i"] for b in x["bomber"]]; x["efter"] = nu + BANG; return       # alle skal nå at se, hvem den sprang hos
        if nu < x["efter"]: return
        if x["variant"] not in ("sidste", "kode"): return s.luk()
        for i in x["bang"]:
            if len(x["lever"]) > 1 and i in x["lever"]: x["lever"].remove(i); x["ude"].append(i); s.felt.pop(i, None); s.vent[i] = "BANG! Du er ude"
        if len(x["lever"]) <= 1: return s.luk()
        n = 2 if len(x["lever"]) > 5 and len(x["bomber"]) > 1 else 1; x["bomber"] = [dict(i=i, sendt=nu) for i in random.sample(x["lever"], n)]
        for u in s.felt.values(): u["ids"] = x["lever"]
        x["spring"] = nu + (s.kodetid(len(x["lever"])) if x["variant"] == "kode" else random.uniform(9, 13)); x["bang"] = []; x["kode"] = {}
        for b in x["bomber"]: s.ny_kode(b["i"])
        s.skift("svar")
    def slut_bombe(s):
        x = s.x; h = [b["i"] for b in x["bomber"]]; v = x["variant"]; med = [i for i in x["lever"] + x["ude"] if i in s.sp]
        if v in ("sidste", "kode"):
            r = [i for i in x["lever"] + x["ude"][::-1] if i in s.sp]
            for n, i in enumerate(r): s.p(i, (12, 8, 5, 3)[n] if n < 4 else 1, "Du overlevede dem alle!" if not n else f"Du blev nr. {n + 1}")
            return s.faerdig([dict(k="stor", v=f"{s.sp[r[0]]['navn']} overlevede!"), dict(k="folk", l=[dict(id=i, under=f"nr. {n + 1}", top=not n) for n, i in enumerate(r)])] if r else [])
        if v == "graadig":
            p = {i: 0 if i in h else int(x["point"].get(i, 0)) for i in med}; r = sorted(med, key=lambda i: -p[i])
            for i in med: s.p(i, min(15, p[i]), "BANG! Du mistede det hele." if i in h else f"Du holdt den i {p[i]} sekunder" if p[i] else "Du turde ikke holde den.")
            return s.faerdig([dict(k="stor", v="💥 BANG!"), dict(k="folk", l=[dict(id=i, under="mistede alt" if i in h else f"{p[i]} sek.", top=not n and bool(p[i])) for n, i in enumerate(r)])])
        for i in med: s.p(i, 0 if i in h else 5, "BANG! Den sprang hos dig." if i in h else "Du slap væk.")
        h = [i for i in h if i in s.sp]; s.faerdig([dict(k="stor", v="💥 BANG!")] + ([dict(k="folk", l=[dict(id=i, under="stod med bomben", top=True) for i in h])] if h else []))
    def pump(s, i, n):
        h = 0 if i in s.x["hold"][0] else 1; m = max(1, len(s.x["hold"][h]))
        if time.time() < s.x["start"] or s.x["taber"] is not None: return
        s.x["luft"][h] += 2 * (1 - .75 * s.x["luft"][h] / 100) * n / m      # tungere, jo større den er, så man kan ramme mellem stregerne
        if s.x["luft"][h] > ZONE[1]: s.x["taber"] = h; s.x["bang"] = time.time()
    def slut_ballon(s):
        """Springer en ballon, vinder de andre. Ellers vinder den største, og helst en, der nåede ind mellem stregerne"""
        l, t = s.x["luft"], s.x["taber"]; navn = ("Guld", "Koral")
        if t is None and max(l) < 1: return s.faerdig([dict(k="tekst", v="Ingen pumpede. Begge balloner er helt flade.")])
        v = 1 - t if t is not None else 0 if l[0] >= l[1] else 1; inde = l[v] >= ZONE[0]
        for n, h in enumerate(s.x["hold"]):
            for i in h: s.p(i, (10 if inde or t is not None else 5) if n == v else 5 if t is None and l[n] >= ZONE[0] else 1, "Jeres hold vandt!" if n == v else "BANG! Jeres ballon sprang." if t is not None else "De andres ballon blev større.")
        s.faerdig([dict(k="stor", v=f"Hold {navn[v]} vinder!"), dict(k="tekst", v=f"BANG! Hold {navn[t]} pumpede ud over stregen." if t is not None else "Tættest på den yderste streg, uden at den sprang." if inde else "Ingen nåede ind mellem stregerne, men deres var størst."), dict(k="folk", l=[dict(id=i, under="", top=True) for i in s.x["hold"][v]])])
    def slut_live(s):
        x = s.x
        if x["pause"]: x["pause"] = time.time(); return          # spillederen vil videre til næste tegning
        f = s.q["fokus"]; o = x["ord"]; svar = {i: v for i, v in s.svarene().items() if i != f}
        r = sorted((i for i, v in svar.items() if v == o), key=lambda i: s.tider[i])
        for n, i in enumerate(r): s.p(i, max(3, 6 - n), "Godt gættet!"); x["ramt"][i] = x["ramt"].get(i, 0) + 1
        s.p(f, min(8, 2 * len(r)), f"{len(r)} gættede din tegning"); v = s.live.get(f) or s.svar.get(f)
        x["vist"].append(dict(af=f, v=v, ord=o)); x["sidste"] = dict(v=v, af=f, ramte=r)
        if x["runde"] < LIVE_RUNDER:
            x["runde"] += 1; s.q["tekst"] = "Ordet var: " + o; s.live_tegner(); x["sidste"]["naeste"] = s.q["fokus"]; s.q["hvordan"] = f"Næste tegner er {s.sp[s.q['fokus']]['navn']}"; return s.live_pause()
        s.q["tekst"] = "Hvad blev der tegnet?"; top = max((s.pl.get(i, (0, ""))[0] for i in s.sp), default=0); l = sorted((i for i in s.sp if s.pl.get(i, (0, ""))[0]), key=lambda i: -s.pl[i][0])
        for i in s.sp:
            tegnede = any(q["af"] == i for q in x["vist"]); n = x["ramt"].get(i, 0); s.pl[i] = (s.pl.get(i, (0, ""))[0], f"Du gættede {n} rigtig{'e' if n != 1 else ''}" + (" og tegnede selv" if tegnede else ""))
        s.faerdig([dict(k="bidrag", l=[dict(v=q["v"], t="foto", af=q["af"], navne=q["ord"]) for q in x["vist"] if q["v"]])] + ([dict(k="folk", l=[dict(id=i, under=f"{s.pl[i][0]} point", top=s.pl[i][0] == top) for i in l[:5]])] if l else [dict(k="tekst", v="Ingen gættede noget.")]))
    def slut_faelles(s):
        r = s.x["sidste"]; ok = bool(r and r["tid"] is not None and r["tid"] <= .5); med = [i for i in s.kan if i in s.sp]
        for i in med: s.p(i, 10 if ok else 0, "Skål! I ramte den sammen!" if ok else "I ramte ikke sammen.")
        sek = lambda v: f"{v:.2f}".replace(".", ",")
        bl = [dict(k="stor", v="🥂 SKÅL!" if ok else "Ikke helt …"), dict(k="tekst", v=f"Der gik {sek(r['tid'])} sekunder fra første til sidste" if r and r["tid"] is not None else "I trykkede ikke alle sammen.")]
        if r: bl.append(dict(k="folk", l=[dict(id=x["id"], under="først" if x["t"] == 0 else "nåede det ikke" if x["t"] is None else f"+{sek(x['t'])} s", top=False) for x in r["l"]]))
        s.faerdig(bl)
    def slut_orden(s):
        l, t = [i for i in s.x["l"] if i in s.sp], [i for i in s.x["tryk"] if i in s.sp]; n = sum(a == b for a, b in zip(l, t)); ok = n == len(l)
        for i in s.felt: s.p(i, 10 if ok else 0 if not l else 5 * n // len(l), "Helt rigtigt!" if ok else f"{n} af {len(l)} rigtige")
        s.faerdig([dict(k="stor", v="I klarede det!" if ok else f"{n} af {len(l)}"), dict(k="tekst", v="Den rigtige rækkefølge"), dict(k="folk", l=[dict(id=i, under=str(m + 1), top=t[m:m + 1] == [i]) for m, i in enumerate(l)])])
    def slut_delt(s):
        svar = s.svarene(); f = s.raa["facit"]; alle = svar and all(v == f for v in svar.values())
        for i, v in svar.items(): s.p(i, (10 if alle else 5) if v == f else 0, "Alle var enige!" if alle else "Rigtigt!" if v == f else "Der tog du fejl.")
        s.faerdig([dict(k="tekst", v=" · ".join(s.raa["spor"])), s.valgblok(svar, s.raa["valg"], f)])
    def slut_mission(s):
        for i in s.felt: s.p(i, 0, "Hold øje med de andre!")
        s.faerdig([dict(k="stor", v="🤫"), dict(k="tekst", v="En af jer er på mission. Hold øje med hinanden!")])
        if s.proeve: return
    def slut_mission2(s):
        m = s.mission; h = m["i"]; svar = s.svarene(); ok = svar.get(h) == "Ja"; r = [i for i, v in svar.items() if i != h and v == h]
        for i in svar:
            if i != h: s.p(i, 5 if i in r else 0, "Du gennemskuede det!" if i in r else "Det var en anden.")
        s.p(h, (10 if ok else 0) + (5 if not r else 0), "Missionen lykkedes!" if ok else "Missionen slog fejl.")
        s.faerdig([dict(k="folk", l=[dict(id=h, under="Lykkedes!" if ok else "Mislykkedes", top=True)]), dict(k="stor", v=m["m"]), dict(k="tekst", v=f"{len(r)} gættede rigtigt")]); s.mission = None
    def slut_tal(s):
        svar = s.svarene(); f = s.q["fokus"]; facit = svar.pop(f, None)
        if facit is None: return s.faerdig([dict(k="tekst", v="Det rigtige tal kom aldrig frem.")])
        r = sorted((abs(v - facit), i) for i, v in svar.items()); s.plads(r); s.p(f, 4, "Tak for tallet!")
        s.faerdig([dict(k="stor", v=str(facit)), dict(k="folk", l=[dict(id=i, under=str(svar[i]), top=not n) for n, (_, i) in enumerate(r)])])
    def efter_svar(s, i):
        if s.q["type"] == "orden" and i not in s.x["tryk"]: s.x["tryk"].append(i)

    def slut(s):
        s.priser = []
        for hvad, navn, om in (("ramt", "Årets menneskekender", "gættede bedst på de andre"), ("peget", "Årets samtaleemne", "fik flest fingre peget på sig"),
                               ("foto", "Årets kameratalent", "fik flest stemmer på sine billeder"), ("tegn", "Årets kunstner", "fik flest stemmer på sine tegninger"), ("skriv", "Årets orakel", "skrev det, I grinede mest ad")):
            top = max((p["tal"].get(hvad, 0) for p in s.sp.values()), default=0)
            if top: s.priser.append(dict(navn=navn, om=om, hvem=[i for i, p in s.sp.items() if p["tal"].get(hvad, 0) == top]))
        s.skift("slut")
    def videre(s, trin):
        if trin != s.trin: return             # dobbeltklik må ikke springe en skærm over
        if s.fase in ("svar", "stem", "affyr"): s.luk()
        elif s.fase == "foer": s.gaa_i_gang()
        elif s.fase == "vis": s.aabn_stem()
        elif s.fase == "afsloer": s.naeste_omg()
        elif s.fase == "klar": s.stemmer = {}; s.skift("affyr", TID["affyr"])
        elif s.fase == "resultat": s.til_lobby() if s.proeve and s.nr >= len(s.plan) else s.naeste()
        elif s.fase == "slut": s.til_lobby()
    def fjern(s, i):
        if i not in s.sp: return
        del s.sp[i]
        if s.fase in ("lobby", "slut"):
            s.priser = [dict(x, hvem=[j for j in x["hvem"] if j != i]) for x in s.priser]; return
        s.felt.pop(i, None)
        if s.fase in ("klar", "affyr"): s.bidrag = [b for b in s.bidrag if b["af"] != i]
        if len(s.sp) < 2: return s.slut()
        if s.fase == "svar" and s.q["type"] == "live":          # smutter tegneren, tager en anden over
            if s.q["fokus"] == i: s.live_tegner(); s.q.update(tekst="Tegneren er smuttet", hvordan=f"Næste tegner er {s.sp[s.q['fokus']]['navn']}"); s.x["sidste"] = None; s.live_pause(4)
            return
        if s.fase == "svar" and s.q["type"] == "hoved" and len(s.sp) >= 3:
            if s.q["fokus"] == i: s.naeste_dilemma()
            return
        if s.fase == "foer" and (s.q["fokus"] == i or len(s.sp) < s.o.get("min", 3)): return s.naeste()
        if s.fase == "svar" and (s.q["fokus"] == i or i in s.x.get("par", []) or not s.felt and s.q["type"] not in ("faelles", "raab", "skub", "staa")): return s.naeste()

    # ---------- det, skærmene får at se ----------
    def stilling(s):
        l = sorted(s.sp.items(), key=lambda x: (-x[1]["point"], x[1]["navn"])); ud = []
        for n, (i, p) in enumerate(l):
            ud.append(dict(id=i, navn=p["navn"], foto=p["foto"], point=p["point"], plads=ud[n-1]["plads"] if n and ud[n-1]["point"] == p["point"] else n + 1))
        return ud
    def faelles(s):
        skjul = s.fase == "svar" and s.q and (s.q["type"] in ("bombe", "klokke") or s.o.get("spil") == "blind" or s.q["type"] in ("faelles", "raab") and s.x.get("start"))     # uret må ikke hjælpe
        ud = dict(fase=s.fase, trin=s.trin, nr=s.nr, runder=len(s.plan), q=s.q, spillere=s.stilling(), rest=round(max(0, s.frist - time.time()), 1) if s.frist and not skjul else None, hurtig=s.fase == "svar" and bool(s.q) and (s.q["type"] in HURTIG or s.o.get("spil") == "lunte"))
        m = s.midnat_rest(); ud["midnat"] = round(m, 2) if m is not None else None; ud["mid"] = s.mid
        if s.mid: ud["rest"] = None
        if s.fase in ("vis", "stem", "afsloer"):
            n = s.nu; ud["omg"] = dict(titel=n["titel"], vis=n.get("vis"), valg=[dict(id=v["id"], v=v["v"], t=v["t"], foer=v.get("foer", "")) for v in n["valg"]], bedst=bool(n.get("bedst")), per=n.get("per"), igen=len(s.omg))
            if s.fase == "afsloer": ud["omg"].update(facit=n["facit"], svar=n.get("svar", ""), hvem={v["id"]: [i for i, x in n["stemmer"].items() if x == v["id"]] for v in n["valg"]})
        return ud
    def tv(s):
        ud = s.faelles(); a = set(s.aktive()); ud["til"] = s.til
        if s.fase in ("resultat", "foer"): ud["sab"] = s.sab; ud["ond"] = s.ond
        if s.fase == "foer": ud["vaed"] = [i for i in s.vaed if i in s.sp]
        ud.update(stemmer=stemmerne(), program=[dict(navn=OPG[k]["navn"], ikon=OPG[k]["ikon"]) for k in s.plan], film=filmene(), kommer=(s.film[s.nr] if s.nr < len(s.film) else None if s.proeve else "slut") if s.film else None, titel=OPG[s.plan[s.nr]]["navn"] if s.plan and s.nr < len(s.plan) else "", filmnu=s.film[s.nr - 1] if s.film and s.nr else None, proeve=s.proeve)
        s.emojier = [e for e in s.emojier if e[3] > time.time() - 4][-60:]; ud.update(egen=s.egen, adminkode=s.adminkode if OFFENTLIG else "", ekstra=s.kan_ekstra(), fest=[f for f in s.fest if f[2] in s.sp], testjob=s.testjob() if time.time() - s.tegner < 5 else None, emojier=[e[:3] for e in s.emojier])
        rest = s.roert + GLEMT - time.time(); ud.update(lukker=max(0, math.ceil(rest)) if rest <= min(LUKVARSEL, GLEMT / 2) else None, kode=s.kode, adresse=ADRESSE, mindst=MINDST, vaek=[i for i in s.sp if i not in a], test=sum(bool(p.get("test")) for p in s.sp.values()))
        if s.fase in ("svar", "stem", "affyr"): ud["skal"] = [i for i in s.sp if s.maa(i)]; ud["svaret"] = [i for i in (s.svar if s.fase == "svar" else s.stemmer) if i in s.sp]
        if s.fase == "svar":
            ud["live"] = s.live; t = s.q["type"]; x = s.x
            if t == "bombe": ud["x"] = dict(har=[b["i"] for b in x["bomber"]], lever=x["lever"], ude=x["ude"], bang=x["bang"], variant=x["variant"], point={i: int(p) for i, p in x["point"].items()}, regn=s.regnestykke(), tilbage=s.bombetid())
            if s.o.get("spil") == "lunte": ud["x"] = dict(lunte=x["lunte"])
            if t == "ballon": ud["x"] = dict(luft=[round(v, 1) for v in x["luft"]], zone=ZONE, taber=x["taber"], hold=x["hold"], start=round(x["start"] - time.time(), 1))
            if t == "klokke": ud["x"] = dict(gaaet=round(time.time() - x["start"], 3), slag=x["slag"], snyd=x["snyd"])
            if t == "faelles": ud["x"] = dict(klar=x["klar"], forsoeg=x["forsoeg"], sidste=x["sidste"], pause=round(max(0, x["pause"] - time.time())) if x["pause"] else 0)
            if t in ("hold", "ven", "halv"): ud["x"] = dict(par=x["par"])
            if t == "maal" and "hold" in x: ud["x"] = dict(par=x["hold"])
            if t == "live": ud["x"] = dict(runde=x["runde"], pause=bool(x["pause"]), sidste=x["sidste"])
            if t == "raab": ud["x"] = dict(tur=x["tur"], hold=x["hold"]); ud["raab"] = s.raab_vis()
            if t == "skub": ud["x"] = {q: x[q] for q in ("variant", "runde", "r", "R", "lever", "ude", "pos", "sum", "film")}
            if t == "staa": ud["x"] = dict(maal=x["maal"]); g = time.time() - x["start"]; ud["loeb"] = dict(t=round(g, 2), skift=[q for q in x["skift"] if q[1] > g - 4 and q[0] < g + 8], pos=x["pos"], taget=x["taget"], laengde=MAAL)
            if x.get("start") and t in ("faelles", "raab"): ud["om"] = round(x["start"] - time.time(), 2)       # skærmen tæller selv ned til dette øjeblik
            if t == "orden": ud["x"] = dict(slags=s.o["slags"], n=len(x["tryk"]))
        if s.fase in ("klar", "affyr"): ud["raketter"] = [dict(af=b["af"], v=b["v"]) for b in s.bidrag]
        if s.fase == "resultat": ud["res"] = s.res; ud["plus"] = {i: p["sidst"] for i, p in s.sp.items()}
        if s.fase == "slut": ud["priser"] = s.priser; ud["minder"] = s.minder
        return ud
    def telefon(s, i):
        ud = s.faelles(); p = s.sp[i]; ud["ur"] = round(time.time() * 1000)
        if s.fase in ("svar", "stem", "affyr"): ud["maa"] = s.maa(i)
        if s.fase == "affyr": ud["svar"] = s.stemmer.get(i)
        ud.update(jeg=i, kode=s.kode, raket="klar" if not p["raket"] else "nu" if p["raket"] == s.nr else "brugt")
        if s.fase == "svar":
            ud.update(svar=s.svar.get(i), ui=s.felt.get(i), besked=s.vent.get(i, ""), sendt=i in s.svar)
            if s.q["type"] == "bombe":
                k = s.x["kode"].get(i); ud.update(har=s.har_bombe(i), regn=dict(tekst=k["tekst"], valg=k["valg"]) if k and not k["loest"] else None, optaget=[b["i"] for b in s.x["bomber"]], bpoint=int(s.x["point"].get(i, 0)) if s.x["variant"] == "graadig" else None, andens=s.regnestykke(), tilbage=s.bombetid(), bang=[s.sp[j]["navn"] for j in s.x["bang"] if j in s.sp], laas=round(max([0] + [LAAS - time.time() + b["sendt"] for b in s.x["bomber"] if b["i"] == i]), 2))
            if s.q["type"] == "skub" and i in s.x["lever"] and s.x["til"] == 0: ud["arena"] = dict(variant=s.x["variant"], r=s.x["r"], R=s.x["R"], pos=s.x["pos"])
            if s.q["type"] == "staa": ud["loeb"] = dict(t=round(time.time() - s.x["start"], 2), pos=s.x["pos"].get(i, 0), taget=s.x["taget"].get(i, 0), laengde=MAAL, maal=s.x["maal"].index(i) + 1 if i in s.x["maal"] else 0)
            if s.q["type"] in ("faelles", "raab") and s.x.get("start"): ud["om"] = round(s.x["start"] - time.time(), 2)
            if s.q["type"] == "ballon": h = 0 if i in s.x["hold"][0] else 1; ud.update(zone=ZONE, taber=s.x["taber"], luft=round(s.x["luft"][h], 1), mithold=h, start=round(s.x["start"] - time.time(), 1))
        if s.fase == "stem": ud["svar"] = s.stemmer.get(i); ud["egne"] = s.egne(i)
        if s.fase in ("stem", "afsloer"): ud["omg"] = dict(ud["omg"], vis=None)     # det, der gættes på, vises kun på fjernsynet
        if s.fase == "resultat": ud["sidst"] = p["sidst"]
        if s.fase in ("resultat", "foer") and s.ond == i: ud["ond"] = [j for j in s.sp if j != i and (j != s.offer or len(s.sp) <= 2)]
        if s.fase == "foer" and s.q.get("vaed"): ud["vaed"] = s.vaed.get(i, "")
        if s.fase == "svar" and s.sab_nu and s.sab_nu["mod"] == i: ud["sab"] = dict(hvad=s.sab_nu["hvad"], af=s.sp[s.sab_nu["af"]]["navn"] if s.sab_nu["af"] in s.sp else "Nogen")
        if s.fase == "lobby" and not s.proeve: h = p.get("hem", {}); ud["hem"] = dict(n=len(h), nr=s.hem_spoerg(p), tekst=HEMMELIGE[s.hem_spoerg(p)]) if len(h) < 3 else dict(n=len(h), nr=-1, tekst="")
        if s.fase == "slut": ud["album"] = s.albummet()
        return ud

    # ---------- telefonens beskeder ----------
    def gem_foto(s, d):
        try: b = base64.b64decode(d.get("foto") or "", validate=True)
        except (ValueError, TypeError): b = b""
        if not jpeg_ok(b): raise Fejl("Billedet kunne ikke bruges. Prøv igen.")
        k = secrets.token_hex(12); s.billeder[k] = b; return k
    def gem_fest(s, i, d):
        """Et billede fra festen, som ikke hører til en opgave. Fjernsynet viser det som polaroid"""
        s.festtal += 1; s.fest.append((s.festtal, s.gem_foto(d), i))
        while len(s.fest) > 40: s.billeder.pop(s.fest.pop(0)[1], None)
    def gem_lyd(s, d):
        try: b = base64.b64decode(d.get("lyd") or "", validate=True)
        except (ValueError, TypeError): b = b""
        if not lydtype(b) or len(b) > MAKS_FOTO: raise Fejl("Lyden kunne ikke bruges. Prøv igen.")
        k = secrets.token_hex(12); s.lyde[k] = b; return k
    def tilmeld(s, d):
        nu = time.time()
        navn = rens(d.get("navn"), 14)
        if not norm(navn): raise Fejl("Skriv dit navn.")
        i = next((k for k, p in s.sp.items() if norm(p["navn"]) == norm(navn)), None); pas = secrets.token_hex(24)
        if i:
            if d.get("igen") is not True: raise Fejl("Det navn er taget.", 409, findes=s.sp[i]["navn"])
            if s.sp[i]["set"] > nu - 12: raise Fejl("Navnet er i brug på en anden telefon. Luk siden dér, og prøv igen om lidt.", 409)
            s.sp[i].update(pas=pas, set=nu)
        else:
            if len(s.sp) >= MAKS_SPILLERE: raise Fejl("Der er ikke plads til flere.")
            i = "p" + secrets.token_hex(4)
            s.sp[i] = dict(navn=navn, pas=pas, set=nu, foto="", point=0, raket=0, sidst=None, tal={})
        return s.telefon(i), pas
    def find(s, pas): return next((k for k, p in s.sp.items() if pas and hmac.compare_digest(p["pas"].encode(), pas.encode())), None)
    def tjek(s, i, u, d):
        """Tager imod et svar, der passer til det, telefonen viser"""
        k, v = u["k"], d.get("svar"); ugyldigt = Fejl("Ugyldigt svar"); tal = lambda x: not isinstance(x, bool) and isinstance(x, (int, float)) and x == x
        if k in ("tegn", "foto"): return s.gem_foto(d)
        if k == "lyd": return s.gem_lyd(d)
        if k == "skriv":
            v = rens(v, u.get("maks", 90))
            if not v: raise Fejl("Skriv noget først.")
            return v
        if k == "liste":
            if not isinstance(v, list) or len(v) != len(u["felter"]): raise ugyldigt
            v = [rens(x, 60) for x in v]
            if not all(v): raise Fejl("Udfyld alle felterne.")
            return v
        if k == "tal":
            if not tal(v) or not 0 <= v < 1e7: raise Fejl("Skriv et tal.")
            return int(v)
        if k in ("valg", "folk"):
            if i in s.svar and u.get("laas"): raise Fejl("Du har kun ét forsøg.")
            if not isinstance(v, str) or v not in (u["valg"] if k == "valg" else [j for j in u["ids"] if j in s.sp]): raise ugyldigt
            return v
        if k == "ja":
            if not isinstance(v, dict) or not isinstance(v.get("ja"), bool) or type(v.get("antal")) is not int or not 0 <= v["antal"] <= u["antal"]: raise ugyldigt
            return dict(ja=v["ja"], antal=v["antal"])
        if k == "rang":
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or sorted(v) != sorted(u["ids"]): raise ugyldigt
            return v
        if k == "flere":
            if not isinstance(v, list) or len(v) != len(u["spoerg"]) or any(x not in u["valg"] for x in v): raise ugyldigt
            return v
        if k == "maal":
            if i in s.svar: raise Fejl("Du har kun ét forsøg.")
            if v is None: return None
            if not tal(v) or not 0 <= v < 1000: raise ugyldigt
            return round(v, 2)
        if k == "sigt":
            if not isinstance(v, list) or len(v) != 2 or not all(tal(q) and abs(q) < 2 for q in v): raise ugyldigt
            q = max(1, math.hypot(*v)); return [v[0] / q, v[1] / q]
        if k == "raab":
            if u["stade"] != "klar" or not isinstance(v, bool): raise ugyldigt
            return v
        if k in ("knap", "tryk", "orden"):
            if i in s.svar: raise Fejl("Du har trykket.")
            if k == "tryk" and s.q["type"] == "faelles" and time.time() < s.x["start"] - .4: raise Fejl("Vent på SKÅL!")
            return True
        raise ugyldigt
    def besked(s, h, d, i):
        p = s.sp[i]; p["set"] = nu = time.time(); s.tik()
        if h != "status": s.roert = nu          # kun rigtige tryk tæller, ikke at siden bare er åben
        if s.mid and h not in ("status", "selfie", "festfoto", "emoji"): raise Fejl("Spillet holder nytårspause.", 409)
        if h == "sabotage": s.saboter(i, d.get("hvad") if isinstance(d.get("hvad"), str) else "", d.get("mod") if isinstance(d.get("mod"), str) else "")
        elif h == "vaed":
            v = d.get("paa")
            if s.fase != "foer" or not s.q.get("vaed"): raise Fejl("For sent. Se op!", 409)
            if not isinstance(v, str) or v not in s.sp: raise Fejl("Ugyldigt valg")
            s.vaed[i] = v
        elif h == "hemmelig":
            v = rens(d.get("svar"), 60); q = d.get("nr")
            if s.fase != "lobby": raise Fejl("Spillet er gået i gang.", 409)
            if not v: raise Fejl("Skriv noget først.")
            if q != s.hem_spoerg(p) or len(p.get("hem", {})) >= 3: raise Fejl("Prøv igen.")
            p.setdefault("hem", {})[q] = v
        elif h == "hemnyt" and s.fase == "lobby":
            gl = p.get("hemq"); kan = [n for n in range(len(HEMMELIGE)) if n != gl and n not in p.get("hem", {}) and n not in p.get("hembrugt", [])]
            if kan: p["hemq"] = random.choice(kan)
        elif h == "selfie":
            gl = p["foto"]; p["foto"] = s.gem_foto(d); s.billeder.pop(gl, None)
        elif h == "festfoto":
            if nu - p.get("festfoto", 0) < 5: raise Fejl("Vent et øjeblik, før du sender det næste.", 429)
            s.gem_fest(i, d); p["festfoto"] = nu
        elif h == "emoji":
            l = d.get("svar"); l = [e for e in l if isinstance(e, str) and e in EMOJIER][:4] if isinstance(l, list) else []
            if nu - p.get("emo", 0) >= .25:                    # højst en håndfuld ad gangen, så ingen kan fylde skærmen alene
                p["emo"] = nu
                for e in l: s.emotal += 1; s.emojier.append((s.emotal, e, i, nu))
        elif h in ("svar", "stem", "raket", "affyr", "skitse", "bombe", "pump", "gnist", "styrke", "skridt"):
            if d.get("trin") != s.trin or s.fase != (h if h in ("stem", "affyr") else "svar"): raise Fejl("For sent. Se op!", 409)
            if h != "raket" and not s.maa(i): raise Fejl("Det er ikke din tur. Se op!", 409)
            if h == "affyr": s.stemmer[i] = True
            elif h == "raket":
                if s.q["type"] == "finale": raise Fejl("Ikke i finalen.")
                if p["raket"] not in (0, s.nr): raise Fejl("Din raket er brændt af.")
                p["raket"] = 0 if p["raket"] else s.nr
            elif h == "stem":
                v = d.get("svar")
                if v not in [x["id"] for x in s.nu["valg"]]: raise Fejl("Ugyldigt svar")
                if v in s.egne(i): raise Fejl("Du kan ikke stemme på dig selv.")
                if s.nu.get("snyd") and any(x["id"] == v and x.get("af") == i for x in s.nu["valg"]): raise Fejl("Det er dit eget falske forsæt. Vælg et andet.")
                if s.nu.get("fart") and i in s.stemmer: raise Fejl("Du har kun ét gæt.")
                s.stemmer[i] = v; s.tider[i] = nu
            elif h == "skitse":
                u = s.felt[i]
                if u["k"] != "tegn" or not (u.get("live") or u.get("blind")): raise Fejl("Ugyldigt svar")
                ny = s.gem_foto(d); s.billeder.pop(s.live.get(i), None); s.live[i] = ny
            elif h == "bombe":
                if s.q["type"] != "bombe": raise Fejl("Ugyldigt svar")
                s.send_bombe(i, d.get("svar"))
            elif h == "gnist":
                v = d.get("svar")
                if s.o.get("spil") != "lunte" or isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1: raise Fejl("Ugyldigt svar")
                s.x["lunte"][i] = round(v, 3)
            elif h == "skridt":
                v = d.get("svar")
                if s.q["type"] != "staa" or not isinstance(v, list) or len(v) > 40 or not all(isinstance(q, (int, float)) and not isinstance(q, bool) for q in v): raise Fejl("Ugyldigt svar")
                s.skridt(i, [max(nu - 1.5, min(nu, q / 1000)) for q in v])
            elif h == "styrke":
                v = d.get("svar")
                if s.q["type"] != "raab" or s.x["tur"] < 0 or isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100: raise Fejl("Ugyldigt svar")
                if -.2 <= nu - s.x["start"] <= RAAB + .8: s.x["maalt"].setdefault(i, []).append(round(v, 1))
            elif h == "pump":
                if s.q["type"] != "ballon" or type(d.get("svar")) is not int: raise Fejl("Ugyldigt svar")
                s.pump(i, max(0, min(12, d["svar"])))
            else:
                v = s.tjek(i, s.felt[i], d); gl = s.svar.get(i)
                if s.felt[i]["k"] in ("tegn", "foto") and gl: s.billeder.pop(gl, None)
                if s.q["type"] == "live" and i == s.q["fokus"]: s.live[i] = v
                s.svar[i] = v; s.tider[i] = nu; s.efter_svar(i); kl = d.get("kl")
                if s.felt[i]["k"] == "tryk" and isinstance(kl, (int, float)) and not isinstance(kl, bool): s.tider[i] = max(nu - 1.2, min(nu, kl / 1000))      # telefonens tidspunkt, omregnet til serverens ur
            s.tik()
        elif h != "status": raise Fejl("Ukendt")
        return s.telefon(i), None
    def vaert(s, h, d):
        if h == "testsvar": return dict(ok=s.tag_testsvar(d))
        if h != "hent": s.roert = time.time()
        if d.get("tegner"): s.tegner = time.time()          # dette fjernsyn kan tegne for testspillerne
        s.tik()
        if h == "midnat": s.mproev = time.time() + 20; s.tik(); return s.tv()
        if h == "til" and d.get("hvad") in s.til and isinstance(d.get("v"), bool): s.til[d["hvad"]] = d["v"]; s.tik(); return s.tv()
        if s.mid:
            if h == "videre": s.mskip = s.mproev if s.mproev and time.time() < s.mproev + MEFTER else nytaar(time.time()); s.tik()
            if h != "test": return s.tv()
        if h == "plan" and s.fase == "lobby": s.laeg_plan(d["runder"] if isinstance(d.get("runder"), int) else 12)
        elif h == "vaelg" and s.fase == "lobby":
            l = d.get("opgaver"); s.egen = list(dict.fromkeys(k for k in l if isinstance(k, str) and k in OPG and not OPG[k].get("skjult")))[:80] if isinstance(l, list) else []; s.plan = []
        elif h == "start": s.start(d["runder"] if isinstance(d.get("runder"), int) else 12)
        elif h == "videre": s.videre(d.get("trin"))
        elif h == "gentag": s.gentag(d.get("trin"))
        elif h == "ekstra": s.ekstra(d.get("trin"))
        elif h == "mere" and s.frist and s.fase != "vis" and d.get("trin") == s.trin: s.frist += 30
        elif h == "test":
            f = d.get("fotos")
            s.saet_test(d["antal"] if isinstance(d.get("antal"), int) else 0, f if isinstance(f, list) else [])
        elif h == "fjern": s.fjern(d.get("id"))
        elif h == "afslut" and s.fase not in ("lobby", "slut"): s.slut()
        return s.tv()

def laes_opgaver():
    with open(os.path.join(HER, "opgaver.json"), encoding="utf-8") as f: o = json.load(f)
    for k, v in o.items():
        v["nr"] = k
        if not hasattr(Spil, "beg_" + v["type"]) or not hasattr(Spil, "slut_" + v["type"]): sys.exit("Ukendt type i opgave " + k)
    q = laes_spoergsmaal()                    # de spørgsmål, spillet havde i forvejen, giver flere varianter
    for k, t in (("24", "peg"), ("29", "hoved"), ("26", "ja")):
        kendt = {x if isinstance(x, str) else x["tekst"] for x in o[k]["tekster"]}
        o[k]["tekster"] += [x for x in q[t] if (x if isinstance(x, str) else x["tekst"]) not in kendt]
    return o
OPG = laes_opgaver()
BRUGT = {}                                    # hvor tit hver opgave har været med, så næste spil får nogle andre
SIKKER = OFFENTLIG.startswith("https")
SPIL = {}                                     # kode -> Spil. Alt herunder kaldes, mens låsen holdes

TALFIL = os.environ.get("TALFIL", "")          # uden den tælles kun, til serveren lukkes
def hent_tal():
    try:
        with open(TALFIL, encoding="utf-8") as f: d = json.load(f)
        return {str(k): {n: int(v.get(n, 0)) for n in ("spil", "spillere", "runder")} for k, v in d.items()}
    except (OSError, ValueError, AttributeError, TypeError): return {}
TAL = hent_tal() if TALFIL else {}            # dato -> antal. Aldrig navne, billeder eller koder
def tael_op(**mere):
    try: import zoneinfo; dag = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Copenhagen"))
    except Exception: dag = datetime.datetime.now()
    t = TAL.setdefault(dag.strftime("%Y-%m-%d"), dict(spil=0, spillere=0, runder=0))
    for k, n in mere.items(): t[k] += n
    if not TALFIL: return
    try:
        with open(TALFIL + ".ny", "w", encoding="utf-8") as f: json.dump(TAL, f)
        os.replace(TALFIL + ".ny", TALFIL)
    except OSError as e: print("Tallene kunne ikke gemmes:", e, flush=True)
def ryd():
    for k in [k for k, x in SPIL.items() if x.roert < time.time() - GLEMT]: del SPIL[k]
def rydder():
    """Glemte spil slettes med billeder og det hele, også når ingen kigger på siden"""
    while True:
        time.sleep(30)
        with laas: ryd()
def ejer_af(x, ejer):
    """På nettet kan flere værter have spil i gang. Kun den browser, der startede spillet, eller som kender adminkoden, må styre det"""
    return not OFFENTLIG or bool(ejer) and ejer in x.ejere
def oversigt(ejer=""):
    ryd()
    nu = time.time(); return dict(maks=MAKS_SPIL, tal=TAL, spil=[dict(kode=x.kode, proeve=x.proeve or "", startet=int(nu - x.startet), stille=int(nu - x.roert), fase=x.fase, nr=x.nr, runder=len(x.plan), test=sum(bool(p.get("test")) for p in x.sp.values()),
                                           antal=sum(not p.get("test") for p in x.sp.values()), egen=ejer_af(x, ejer),
                                           rigtige=[p["navn"] for p in x.sp.values() if not p.get("test")] if ejer_af(x, ejer) else []) for x in SPIL.values()])
def spilleder(h, d, ejer=""):
    ryd()
    if h == "liste": return oversigt(ejer)
    if h == "nyt":
        if len(oversigt()["spil"]) >= MAKS_SPIL: raise Fejl(f"Der kan højst køre {MAKS_SPIL} spil ad gangen. Luk et af de andre først.")
        x = Spil(); x.ejere.add(ejer); SPIL[x.kode] = x; return dict(kode=x.kode)
    if h == "opgaver": return dict(film=filmene(), vilde=VILDE, sikker=SIKKER, opgaver=[dict(o, film=rundefilm(o) if k != "63" else "finale", sensor=kraever_sikker(o)) for k, o in OPG.items()])
    if h == "proev":
        k = str(d.get("opgave"))
        if k not in OPG or OPG[k].get("skjult"): raise Fejl("Ukendt opgave")
        for g in [g for g, x in SPIL.items() if x.proeve and ejer_af(x, ejer)]: del SPIL[g]        # kun én prøve ad gangen til hver vært
        if len(oversigt()["spil"]) >= MAKS_SPIL: raise Fejl(f"Der kan højst køre {MAKS_SPIL} spil ad gangen. Luk et af de andre først.")
        x = Spil(k); x.ejere.add(ejer); SPIL[x.kode] = x; return dict(kode=x.kode)
    x = SPIL.get(str(d.get("spil")))
    if not x:
        if h == "luk": return oversigt(ejer)
        raise Fejl("Spillet er lukket.", 404)
    if h == "laasop":
        nu = time.time(); x.kodefejl = [t for t in x.kodefejl if t > nu - 60]
        if len(x.kodefejl) >= 5: raise Fejl("For mange forsøg. Vent et minut.", 429)
        if not ejer: raise Fejl("Genindlæs siden, og prøv igen.")
        if not hmac.compare_digest(str(d.get("kode", "")).strip().encode(), x.adminkode.encode()): x.kodefejl.append(nu); raise Fejl("Forkert adminkode.")
        x.ejere.add(ejer); return dict(kode=x.kode)
    if not ejer_af(x, ejer): raise Fejl("Spillet er låst. Skriv adminkoden for at styre det.", 423)
    if h == "luk": del SPIL[x.kode]; return oversigt(ejer)
    return x.vaert(h, d)
def telefonen(h, d, pas):
    """Koden bestemmer, hvilket spil man kommer med i. Bagefter er det telefonens egen nøgle"""
    ryd(); x = next((x for x in SPIL.values() if x.find(pas)), None)
    if h == "tilmeld":
        nu = time.time(); kodefejl[:] = [t for t in kodefejl if t > nu - 60]
        if len(kodefejl) >= 30: raise Fejl("For mange forsøg. Vent et minut.", 429)
        nyt = SPIL.get(rens(d.get("kode"), 8).upper())
        if not nyt: kodefejl.append(nu); raise Fejl("Koden passer ikke. Se på fjernsynet.", 403)
        ud = nyt.tilmeld(d); nyt.roert = nu
        if x and x is not nyt and x.fase == "lobby": x.fjern(x.find(pas))      # skiftede spil, før det gamle gik i gang
        return ud
    if not x: return dict(fase="ny"), None
    return x.besked(h, d, x.find(pas))
ADRESSE = ""
SIDER = {"/": "telefon.html", "/tv": "tv.html", "/oversigt": "oversigt.html", "/status": "status.html", "/qr.js": "qr.js", "/skrift.woff2": "skrift.woff2", "/grafik.js": "grafik.js", "/testspillere.js": "testspillere.js", "/vaert.js": "vaert.js", "/replikker.json": "replikker.json", "/toastmaster.glb": "toastmaster.glb", "/plakat.jpg": "plakat.jpg", "/scene.jpg": "scene.jpg"}
VAERTSSIDER = ("tv.html", "oversigt.html", "status.html")
TYPER = dict(html="text/html; charset=utf-8", js="text/javascript; charset=utf-8", json="application/json; charset=utf-8", glb="model/gltf-binary", jpg="image/jpeg", woff2="font/woff2")

LOGIN = """<!DOCTYPE html><html lang="da"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Spilleder</title>
<style>body{margin:0;min-height:100vh;display:grid;place-content:center;gap:16px;background:#26164f;color:#fff3dc;font:20px sans-serif}input,button{font:inherit;padding:14px;border-radius:12px;border:0;width:100%;box-sizing:border-box;margin-top:12px}button{background:#ff6f59;font-weight:700}</style>
<form><label>Spillederens kode<input type="password" autocomplete="current-password" autofocus></label><button>Åbn fjernsynet</button><p role="alert"></p></form>
<script>document.forms[0].onsubmit=async e=>{e.preventDefault();const r=await fetch("/login",{method:"POST",body:JSON.stringify({h:"login",kode:document.querySelector("input").value})});if(r.ok)location.reload();else document.querySelector("p").textContent=(await r.json()).fejl}</script></html>""".encode()

class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128                  # standarden er 5, og så afvises telefoner, når alle svarer på én gang

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60
    def log_message(s, *a): pass
    def ud(s, krop, kode=200, typ="application/json; charset=utf-8", ekstra=(), cache="no-store"):
        if not isinstance(krop, bytes): krop = json.dumps(krop, ensure_ascii=False).encode()
        s.send_response(kode); s.send_header("Content-Type", typ); s.send_header("Content-Length", str(len(krop)))
        s.send_header("Cache-Control", cache); s.send_header("X-Content-Type-Options", "nosniff"); s.send_header("X-Frame-Options", "DENY")
        for k, v in ekstra: s.send_header(k, v)
        s.end_headers(); s.wfile.write(krop)
    def er_vaert(s):
        """Fjernsynets side udleveres kun til computeren selv"""
        if OFFENTLIG:
            c = SimpleCookie(s.headers.get("Cookie", "")); return "vaert" in c and hmac.compare_digest(c["vaert"].value.encode(), VAERTSPAS.encode())
        return s.client_address[0] == "127.0.0.1" and (s.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")
    def ejer(s):
        c = SimpleCookie(s.headers.get("Cookie", "")); v = c["ejer"].value if "ejer" in c else ""
        return v if re.fullmatch(r"[0-9a-f]{48}", v) else ""
    def film(s, mappe, navn):
        """Film sendes i bidder, for Safari afspiller ikke video uden Range"""
        f = os.path.join(HER, mappe, navn); typ = dict(film="video/mp4", still="image/jpeg").get(mappe, "audio/mpeg")
        if not re.fullmatch(r"[a-z0-9_-]+\.(mp4|mp3|jpg)", navn) or not os.path.isfile(f): return s.ud(dict(fejl="Findes ikke"), 404)
        alt = os.path.getsize(f); m = re.fullmatch(r"bytes=(\d*)-(\d*)", s.headers.get("Range") or ""); fra, til = 0, alt - 1
        if m and (m[1] or m[2]):
            if m[1]: fra, til = int(m[1]), min(int(m[2] or alt), alt - 1)
            else: fra = max(0, alt - int(m[2]))
            if fra > til: return s.ud(b"", 416, typ, [("Content-Range", f"bytes */{alt}")])
        else: m = None
        s.send_response(206 if m else 200); s.send_header("Content-Type", typ); s.send_header("Accept-Ranges", "bytes")
        s.send_header("Content-Length", str(til - fra + 1)); s.send_header("Cache-Control", "private, max-age=3600"); s.send_header("X-Content-Type-Options", "nosniff")
        if m: s.send_header("Content-Range", f"bytes {fra}-{til}/{alt}")
        s.end_headers()
        try:
            with open(f, "rb") as fil:
                fil.seek(fra); rest = til - fra + 1
                while rest > 0:
                    b = fil.read(min(65536, rest))
                    if not b: break
                    s.wfile.write(b); rest -= len(b)
        except (BrokenPipeError, ConnectionResetError): s.close_connection = True      # browseren springer i filmen
    def do_GET(s):
        sti = s.path.split("?")[0]
        if sti.startswith(("/film/", "/stemme/", "/musik/", "/still/")): return s.film(*sti[1:].split("/", 1))
        if sti.startswith("/foto/"):
            with laas: b = next((x.billeder[sti[6:]] for x in SPIL.values() if sti[6:] in x.billeder), None)
            return s.ud(b, typ="image/jpeg", cache="private, max-age=3600") if b else s.ud(dict(fejl="Findes ikke"), 404)
        if sti.startswith("/lyd/"):
            with laas: b = next((x.lyde[sti[5:]] for x in SPIL.values() if sti[5:] in x.lyde), None)
            return s.ud(b, typ=lydtype(b), cache="private, max-age=3600") if b else s.ud(dict(fejl="Findes ikke"), 404)
        if sti == "/album.zip":
            c = SimpleCookie(s.headers.get("Cookie", "")); pas = c["spiller"].value if "spiller" in c else ""
            with laas:
                x = next((x for x in SPIL.values() if x.find(pas)), None)
                if not x or x.fase != "slut": return s.ud(dict(fejl="Billederne kan hentes, når spillet er slut."), 404)
                if not x.zip or x.zip[0] != len(x.albummet()):
                    b = io.BytesIO()
                    with zipfile.ZipFile(b, "w") as z:
                        for n, k in enumerate(x.albummet(), 1): z.writestr(f"hvem-ellers-{n:03d}.jpg", x.billeder[k])
                    x.zip = (len(x.albummet()), b.getvalue())
                krop = x.zip[1]
            return s.ud(krop, typ="application/zip", ekstra=[("Content-Disposition", 'attachment; filename="Hvem ellers - billeder.zip"')])
        f = SIDER.get(sti)
        if f in VAERTSSIDER and OFFENTLIG and not s.er_vaert(): return s.ud(LOGIN, typ="text/html; charset=utf-8")
        if not f or (f in VAERTSSIDER and not s.er_vaert()): return s.ud(dict(fejl="Findes ikke"), 404)
        with open(os.path.join(HER, f), "rb") as fil: krop = fil.read()
        if f in VAERTSSIDER: krop = krop.replace(b"__NOEGLE__", NOEGLE.encode())
        ny = [("Set-Cookie", f"ejer={secrets.token_hex(24)}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000" + ("; Secure" if OFFENTLIG else ""))] if f in VAERTSSIDER and not s.ejer() else []
        s.ud(krop, typ=TYPER[f.rsplit(".", 1)[1]], ekstra=ny, cache="private, max-age=600" if f.endswith((".glb", ".jpg", ".woff2")) else "no-store")
    def do_POST(s):
        try:
            try: n = int(s.headers.get("Content-Length") or 0)
            except ValueError: n = -1
            if not 0 <= n <= MAKS_FOTO * 2: s.close_connection = True; raise Fejl("For stort", 413)
            raa = s.rfile.read(n)
            try: d = json.loads(raa)
            except ValueError: raise Fejl("Ugyldig besked")
            if not isinstance(d, dict) or not isinstance(d.get("h"), str): raise Fejl("Ugyldig besked")
            sti = s.path.split("?")[0]
            if sti == "/vaert":
                if not hmac.compare_digest((s.headers.get("X-Vaert") or "").encode(), NOEGLE.encode()): raise Fejl("Ingen adgang", 403)
                with laas: ud = spilleder(d["h"], d, s.ejer())
                return s.ud(ud)
            if sti == "/login" and OFFENTLIG:
                nu = time.time()
                with laas:
                    loginfejl[:] = [t for t in loginfejl if t > nu - 60]
                    if len(loginfejl) >= 10: raise Fejl("For mange forsøg. Vent et minut.", 429)
                    if not hmac.compare_digest(str(d.get("kode", "")).strip().lower().encode(), VAERTSKODE.lower().encode()): loginfejl.append(nu); raise Fejl("Forkert kode.", 403)
                return s.ud(dict(ok=True), ekstra=[("Set-Cookie", f"vaert={VAERTSPAS}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=86400")])
            if sti != "/api": raise Fejl("Findes ikke", 404)
            c = SimpleCookie(s.headers.get("Cookie", ""))
            with laas: ud, pas = telefonen(d["h"], d, c["spiller"].value if "spiller" in c else "")
            s.ud(ud, ekstra=[("Set-Cookie", f"spiller={pas}; Path=/; HttpOnly; SameSite=Strict; Max-Age=86400" + ("; Secure" if OFFENTLIG else ""))] if pas else ())
        except Fejl as e: s.ud(dict(fejl=e.t, **e.mere), e.k)

if __name__ == "__main__":
    kun, adr = "--kun-her" in sys.argv, "127.0.0.1"
    if OFFENTLIG:
        if not OFFENTLIG.startswith("https://"): sys.exit("ADRESSE skal begynde med https://")
        if len(VAERTSKODE) < 3: sys.exit("VAERTSKODE skal være på mindst 3 tegn.")
        kun = True                                 # kun proxyen på samme maskine må komme ind
    if not kun:
        k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: k.connect(("192.0.2.1", 9)); adr = k.getsockname()[0]
        except OSError: print("Fandt ikke noget wifi. Telefonerne kan ikke være med.")
        k.close()
    ADRESSE = OFFENTLIG + "/" if OFFENTLIG else f"http://{adr}:{PORT}/"
    try: srv = Server((os.environ.get("BIND", "127.0.0.1") if kun else "0.0.0.0", PORT), H)
    except OSError: sys.exit(f"Port {PORT} er optaget. Kører spillet allerede i et andet vindue?")
    print(f"Fjernsynet:  http://127.0.0.1:{PORT}/tv\nTelefoner:   {ADRESSE}\nLuk spillet med Ctrl+C.", flush=True)
    if "--aabn" in sys.argv:
        import webbrowser; webbrowser.open(f"http://127.0.0.1:{PORT}/tv")
    threading.Thread(target=rydder, daemon=True).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
