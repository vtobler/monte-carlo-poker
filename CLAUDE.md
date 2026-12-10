# Monte Carlo Cup – Anweisungen für Claude

## Wer ich bin
Mathe-Studentin im 1. Semester an der ETH. Python-Anfängerin.
Dieser Bot spielt am Monte Carlo Cup (ETH Quant Finance Club, 11.12.2026).
KI ist erlaubt, aber ich muss jede Zeile erklären können, falls ich gewinne.

## Wie du mir hilfst
- Erkläre alles ganz einfach, kurze Sätze, keine Fachwörter ohne Erklärung.
- Mach nur KLEINE Änderungen. Zu jeder Änderung: 2 Sätze, was und warum.
- Ändere nie etwas, das ich nicht verlangt habe.
- Vor jeder Änderung: erinnere mich an einen Git-Commit, damit ich zurück kann.
- Nach jeder Änderung: `python tests.py` laufen lassen.
- `main` muss immer funktionieren. Grössere Umbauten nur auf einem eigenen Branch.
- Schreib keinen Code, den ich nicht verstehen kann. Einfach vor clever.

## Was wir über den Cup wissen
- Eigener, vorbereiteter Bot ist erlaubt, alles auf dem Laptop darf benutzt werden.
- Starter Kit kommt am Tag, mit den Regeln (z.B. erlaubte Raise-Grössen).
- Grundregeln bleiben gleich, pro Runde kommen Spezialregeln dazu.
- 3 Runden, die letzte zählt mehr. Man kann ins Minus gehen (kein Ausscheiden).
- Spieler pro Tisch: unklar (heads-up oder mehrere Bots an einem Tisch).
- Rangliste zeigt Siege/Niederlagen gegen jedes Team.

## Codewörter
- `REGEL: …` → Analyse: was ändert sich strategisch und im Code, welche Schalter in config.py
- `KIT:` → Übersetzer zwischen Starter Kit und meinem Bot bauen
- `CRASH:` + Fehler → Ursache finden, kleinste Lösung
- `SPEED` → TRIALS ans Zeitlimit anpassen (mit tests.py messen)
- `ROLLBACK` → Git-Befehle zurück zur letzten funktionierenden Version
- `ERKLÄR: …` → den Code-Teil in 3 einfachen Sätzen erklären
- `RUNDE X FERTIG:` + Ergebnisse → was lief gut, was ändern wir

## Wichtigste Regel am Cup
Ein Bot, der läuft, schlägt einen perfekten Bot, der abstürzt.
Zuerst testen, dann anpassen.

## Checkliste für jeden neuen Übersetzer (KIT:)
- `amount = max(amount, MIN_RAISE)` mit dem Minimum aus dem neuen Starter Kit
  (sonst wird "raise 0" ungültig)
- Wenn Raise nicht erlaubt oder zu wenig Chips: call/check als Notlösung
- Danach mit einem Probespiel testen
- In tests.py Teil 8 den Dateinamen auf den neuen Übersetzer ändern (bisher captain.py)

## Team
- Teammate arbeitet nur auf seinem eigenen Branch.
- Nur ich merge auf main, nach Test mit tests.py.
- main ist auf GitHub geschützt (Ruleset protect-main).

## Vor dem Cup
- Auf main wechseln: `git switch main` (Sparring lief auf dem Branch `sparring`).
- Vor jeder Runde ein Backup-Tag setzen: `git tag runde-1` und `git push origin runde-1`.