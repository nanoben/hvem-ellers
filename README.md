# Hvem ellers?!

Nytårsspil til fjernsyn og telefoner. 3-16 spillere, alle på egen telefon.

## Hent og spil
1. Hent zip-filen under [Releases](../../releases/latest), og pak den helt ud.
2. Dobbeltklik på **Start paa Mac.command** eller **Start paa Windows.bat**.
3. Scan QR-koden på fjernsynet med telefoner på samme wifi.

Spillet kræver [Python 3](https://www.python.org/downloads/), som er gratis. Advarer Mac eller Windows ved start, så se `LAES MIG.txt`.

46 af de 50 opgaver kan spilles på almindeligt wifi. De sidste fire bruger mikrofon eller bevægelse, kræver https og springes over af sig selv.

## Ret i spillet
- Opgaver: `spil/opgaver.json`
- Replikker: `spil/replikker.json`
- Server: `spil/server.py` (kun Pythons standardbibliotek)
- Fjernsyn og telefon: `spil/tv.html` og `spil/telefon.html`

Skrifttypen Figtree er udgivet under SIL Open Font License. Licensen ligger i `spil/`.
