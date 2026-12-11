# Monte Carlo Cup – Anweisungen für Claude

## Wer ich bin
Mathe-Studentin im 1. Semester an der ETH. 
Dieser Bot spielt am Monte Carlo Cup (ETH Quant Finance Club, 11.12.2026).
KI ist erlaubt, aber ich muss jede Zeile erklären können, falls ich gewinne.

## Wie du mir hilfst
- Erkläre alles ganz einfach, kurze Sätze, keine Fachwörter ohne Erklärung.
- Mach nur KLEINE Änderungen. Zu jeder Änderung: 2 Sätze, was und warum.
- Ändere nie etwas, das ich nicht verlangt habe.
- Vor jeder Änderung: erinnere mich an einen Git-Commit oder ein Tag, damit ich zurück kann.
- Nach jeder Änderung: `python tests.py` laufen lassen.
- `main` muss immer funktionieren. Grössere Umbauten nur auf einem eigenen Branch.
- Eine Änderung kommt nur auf main, wenn sie im Sparring gegen das ganze Feld
  klar besser ist und gegen keinen Gegnertyp deutlich schlechter.

## Was wir über den Cup wissen
- Eigener, vorbereiteter Bot ist erlaubt, alles auf dem Laptop darf benutzt werden.
- Starter Kit kommt am Tag, mit den Regeln (z.B. erlaubte Raise-Grössen).
- Grundregeln bleiben gleich, pro Runde kommen Spezialregeln dazu.
- 3 Runden, die letzte zählt mehr. Man kann ins Minus gehen (kein Ausscheiden, Cash-Format).
- Spieler pro Tisch: unklar (heads-up oder mehrere Bots an einem Tisch).
- Rangliste zeigt Siege/Niederlagen gegen jedes Team.
- Die meisten Teams haben sich kaum vorbereitet: viele einfache KI-Bots erwartet.

## Stand des Bots (main, 10.12. abends)
- Smart-Bot: Preflop-Tabelle, Monte Carlo (TRIALS = 500), Ranges, Opponent Tracking, smarte Raises.
- "Locker"-Zahlen aktiv: RAISE_FREE 0.52, RAISE_BET 0.57, HALF_POT_WIN 0.65,
  POT_WIN 0.78, ALL_IN_WIN 0.88 (alte Werte stehen als Kommentar in config.py).
- ACTIVE_OPPONENTS = True: am Tisch rechnet der Bot nur gegen Gegner, die noch in der Hand sind.
  Heads-up ändert sich nichts.
- MIX_SIZES = True: zwischen halbem und ganzem Pot wird zufällig gewählt. Ausschalten mit MIX_SIZES = False.
- Schalter standardmässig: OPPONENTS = 1, SURVIVAL = False, USE_PUSHFOLD = False.
- Sparring-Ergebnis: gegen das Feld ca. +355 BB/100, gegen starke Bots etwa unentschieden,
  am 5er-Tisch klar im Plus. 0 Abstürze, 0 ungültige Züge.

## Sicherungen (Git-Tags)
- `vor-locker`: mit active-opponents, alte Raise-Zahlen → `git checkout vor-locker`
- `vor-locker-aktiv`: Bot ohne beide Änderungen → `git checkout vor-locker-aktiv`
- Vor jeder Runde ein neues Tag: `git tag runde-1` und `git push origin runde-1`
- Reserve-Branch `anti-bluff`, bringt laut Sparring kaum etwas (Schwelle 0.6 wird selten
  erreicht). Nur nutzen, wenn ein Gegner extrem oft setzt. Aktivieren:
  1. `git switch anti-bluff` und `git pull`
  2. In config.py: `LOOSEN_VS_AGGRO = True`
  3. Im Übersetzer, neben `careful`:
     `aggressive = self.turns > 0 and self.opp_bets / self.turns > AGGRO_LIMIT`
     und `decide(..., careful=careful, aggressive=aggressive)`
  4. `python tests.py`, dann ein Probespiel. Zurück: `git switch main`

## Codewörter
- `REGEL: …` → Analyse: was ändert sich strategisch und im Code, welche Schalter in config.py
- `KIT:` → Übersetzer zwischen Starter Kit und meinem Bot bauen
- `SPARRING:` → meinen übersetzten Bot im neuen Kit gegen die Sparring-Bots spielen lassen
- `CRASH:` + Fehler → Ursache finden, kleinste Lösung
- `SPEED` → TRIALS ans Zeitlimit anpassen (mit tests.py messen)
- `ROLLBACK` → Git-Befehle zurück zur letzten funktionierenden Version
- `ERKLÄR: …` → den Code-Teil in 3 einfachen Sätzen erklären
- `RUNDE X FERTIG:` + Ergebnisse → was lief gut, was ändern wir

## Wichtigste Regel am Cup
Ein Bot, der läuft, schlägt einen perfekten Bot, der abstürzt.
Zuerst testen, dann anpassen.

## Checkliste für jeden neuen Übersetzer (KIT:)
- Am Cup zuerst `git switch -c cup` (eigener Branch, main bleibt sauber).
- Kit-Dateien und Übersetzer direkt neben bot.py legen (kein Unterordner),
  damit `from bot import decide` funktioniert.
- `amount = max(amount, MIN_RAISE)` mit dem Minimum aus dem neuen Starter Kit
  (sonst wird "raise 0" ungültig)
- Wenn Raise nicht erlaubt oder zu wenig Chips: call/check als Notlösung
- Am Tisch: Gegner zählen, die noch nicht gefoldet haben, und
  `decide(..., opponents=opponents_in_hand(anzahl))` aufrufen. Heads-up: nichts tun.
- Wenn mehrere Spieler am Tisch: OPPONENTS in config.py anpassen.
- In tests.py Teil 8 den Dateinamen auf den neuen Übersetzer ändern (bisher captain.py)
- Danach `python tests.py` und ein Probespiel / SPARRING:
- Am Ende jedes Matches eine kurze Statistik pro Gegner ausgeben
  (wie oft er setzt, wie oft ich gegen ihn folde).
- Idee: Wenn das Kit eine Gegner-ID liefert, das Tracking pro Gegner in einer Datei
  speichern (Langzeit-Gedächtnis über die Runden).

## Sparring (sparring.py)
- `python sparring.py feld 3000`: mein Bot gegen ein gemischtes Feld (50 % einfach, 30 % verbessert, 20 % stark)
- `python sparring.py tisch 6000`: 5-Spieler-Tisch
- Achtung: "Normal" spielt jetzt mit den locker-Zahlen. "Smart locker" ist damit gleich wie mein Bot.
- Unterschiede nur ernst nehmen, wenn sie grösser als die Unsicherheit (±) sind.

## Strategie über die 3 Runden
- Runde 1: Bot schnell und fehlerfrei zum Laufen bringen. Beobachten, gegen wen wir verlieren.
- Runde 2: Aus Runde 1 lernen, Schalter an die Spezialregel anpassen.
- Runde 3 (zählt mehr): nur Bewährtes, keine Experimente.
  Falls wir vor Runde 3 weit hinten liegen: mehr Risiko überlegen.
- Nach jeder Runde unten 2–3 Zeilen notieren: Regel, Änderung, Ergebnis.
- Bei jedem KIT: und jeder neuen Regel auch fragen: Ändert die Regel die Strategie?
  Beispiele: Raise-Limit → weniger Druck möglich, eher callen. Ante → mehr Geld im Pot,
  aggressiver. Mehr Spieler → enger spielen. Kurze Stacks → Push/Fold prüfen.
  Kurzes Zeitlimit → TRIALS runter.
- Anpassen nur über Schalter in config.py. Neuer Code nur, wenn er getestet ist
  (tests.py + SPARRING:).

## Modelle
- Standard: Opus 5.5. Für schwierige Regeln oder hartnäckige Fehler: /model → Fable.
- Pro Runde ein neuer Chat, dieses Dokument wird automatisch geladen.

## Team
- Teammate arbeitet nur auf seinem eigenen Branch.
- Nur ich merge auf main, nach Test mit tests.py.
- main ist auf GitHub geschützt (Ruleset protect-main).

## Vor dem Cup
- Auf main sein: `git switch main` und `git pull`.
- Laptop laden, Ladekabel mitnehmen.
- Zuerst `python tests.py` auf dem Cup-Laptop (SPEED prüfen).

## Notizen pro Runde
- Runde 1:
- Runde 2:
- Runde 3:
