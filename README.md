# Hvem ellers?! 🥂

**Et nytårsspil til fjernsynet, hvor alle spiller med på deres egen telefon.** En toastmaster af ristet brød styrer aftenen, og han bliver mere og mere fuld undervejs.

### [⬇️ Hent spillet (zip, 312 MB)](https://github.com/nanoben/hvem-ellers/releases/latest/download/Hvem-ellers.zip)

![Lobbyen på fjernsynet med QR-kode, spillere og toastmasteren](billeder/lobby.jpg)

- **3-16 spillere.** Man scanner en QR-kode og er med. Ingen app og ingen konto.
- **50 opgaver.** Tegn, tag billeder, dyst, stem på hinanden, og send bomben videre.
- **Dansk hele vejen**, også når toastmasteren taler.
- **Kører på din egen computer.** Navne, billeder og point ligger kun i hukommelsen og er væk, når du lukker spillet.

## Kom i gang

Du skal bruge en computer, der er sat til fjernsynet, og telefoner på **samme wifi**.

1. **Hent** zip-filen ovenfor, og pak den helt ud.
2. **Installér [Python 3](https://www.python.org/downloads/)**, hvis du ikke har det (3.9 eller nyere). Det er gratis. På Windows skal du sætte flueben ved "Add python.exe to PATH".
3. **Start spillet** ved at dobbeltklikke på **Start paa Mac.command** eller **Start paa Windows.bat**.
4. **Scan QR-koden** på fjernsynet. Så er I i gang.

Mellemrum eller Enter går videre på fjernsynet.

> [!TIP]
> Prøv det alene inden festen: Vælg et antal under **Flere valg → Testspillere**, så svarer de selv.

## Sådan ser det ud

| Isflagen: skub de andre i vandet | Raketfinalen: fyr din egen tegning af |
|---|---|
| ![Seks spillere står klar på en isflage](billeder/isflagen.jpg) | ![Tegnede raketter og fyrværkeri over en by](billeder/raketfinalen.jpg) |

På telefonen tegner, sigter, stemmer og swiper man. Mellem opgaverne kan man sende emojier op på fjernsynet.

![Fire telefonskærme: lobby, tegning på uniform, Isflagen og affyring af raket](billeder/telefoner.jpg)

## Opgaverne

| | Antal | For eksempel |
|---|:-:|---|
| ✏️ **Tegn** | 13 | Nytårstalen, Blindtegning, Kransekage-stafet |
| 📸 **Kamera** | 10 | Bordbombe-ansigtet, Guldjagt, Zoom-gåden |
| 💣 **Bomber og bevægelse** | 11 | Kodebomben, Bordbomben går rundt, Klokkeslaget |
| 🤔 **Quiz og hemmeligheder** | 5 | Dilemma, Par-testen, Hemmelig mission |
| 👉 **Peg på hinanden** | 3 | Hvem er mest tilbøjelig til?, Ranglisten |
| 🧊 **Dyster** | 3 | Isflagen, Toast-curling, 1, 2, 3, stå! |
| 🎈 **Sammen** | 2 | Pump ballonen, Fælles skål |
| 💬 **Skriv** | 1 | Tre ord |
| 🎤 **Råb** | 1 | Råb nedtællingen |
| 🚀 **Finale** | 1 | Raketfinalen |

Spillet blander selv opgaverne og slutter med Raketfinalen. Du kan også sætte din egen aften sammen med **Vælg opgaver** i lobbyen:

![Listen, hvor man vælger opgaver](billeder/vaelg-opgaver.jpg)

Nogle opgaver kræver fire eller fem spillere. Er I færre, bliver de sprunget over.

## Hvis noget driller

| Problem | Løsning |
|---|---|
| **Mac'en vil ikke åbne startfilen** | Gå til Systemindstillinger → Anonymitet og sikkerhed, rul ned, og tryk "Åbn alligevel". |
| **Windows advarer** | Tryk "Flere oplysninger" og derefter "Kør alligevel". |
| **Telefonerne kan ikke komme på** | Tjek, at de er på samme wifi og ikke på et gæstenet. Sig ja, hvis computeren spørger, om Python må bruge netværket. |
| **Det hakker** | Vælg **Flere valg → Grafik: let**. |
| **Spillet er lukket** | Det lukker, når ingen har spillet i 30 minutter. Fjernsynet advarer de sidste to minutter, og et tryk holder det i gang. |
| **En spiller røg af** | Skriv det samme navn igen. Pointene er der stadig. |
| **Browserens menuer fylder på en iPhone** | Tryk på Del og "Føj til hjemmeskærm", og åbn spillet derfra. |
| **Nogle opgaver mangler** | Fire opgaver bruger mikrofon eller bevægelse, og det tillader telefoner kun på https. De andre 46 virker på almindeligt wifi. |

## For nørder

Serveren er én Python-fil uden ekstra pakker. Fjernsyn og telefoner er almindelige websider.

```
git clone https://github.com/nanoben/hvem-ellers.git
cd hvem-ellers/spil
python3 server.py --aabn
```

| Fil | Indhold |
|---|---|
| `spil/opgaver.json` | Opgavernes tekster, tid og mindste antal spillere |
| `spil/spoergsmaal.json` | Ekstra spørgsmål og dilemmaer |
| `spil/replikker.json` | Det, toastmasteren siger |
| `spil/server.py` | Regler, point og server |
| `spil/tv.html`, `spil/telefon.html` | De to skærme |
| `spil/film/`, `spil/stemme/`, `spil/musik/` | Film, stemme og musik |

**Egne opgaver:** Ret i `opgaver.json`, og start igen. `{navn}` bliver til en tilfældig spiller.

**På din egen server:** Så virker alle 50 opgaver, og der kan køre op til 12 spil ad gangen. Kør den bag en https-proxy, der sender videre til port 8795:

```
ADRESSE=https://dit-domæne.dk/ VAERTSKODE=vælg-din-egen python3 server.py
```

Fjernsynet ligger på `/tv` og kræver værtskoden. Kør kun én udgave ad gangen, for alt ligger i hukommelsen.

---

Skrifttypen [Figtree](https://github.com/erikdkennedy/figtree) er udgivet under SIL Open Font License. Skål, og godt nytår! 🎆
