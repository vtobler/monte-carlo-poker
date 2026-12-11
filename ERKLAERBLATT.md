# Erklärblatt: Wie mein Poker-Bot funktioniert

Für die Jury, ganz einfach erklärt. Zu jedem Teil: was, warum, wie, getestet, KI-Hilfe.

---

## 1. Monte Carlo und decide (die Grundidee)

**Was:** `equity.py` schätzt meine Gewinnchance. `decide` in `bot.py` entscheidet damit: fold, check, call oder raise.

**Warum:** Die genaue Gewinnchance gegen unbekannte Karten ist zu schwer auszurechnen. Schätzen geht schnell und ist genau genug.

**Wie:** Ich spiele die Hand 500-mal zufällig zu Ende (zufällige Gegnerkarten, zufällige restliche Tischkarten) und zähle, wie oft ich gewinne. Dann vergleiche ich mit den Pot Odds: "Was ich zahlen muss ÷ Pot, nachdem ich gezahlt habe".
*Beispiel:* Im Pot sind 100, ich muss 50 zahlen. Pot Odds = 50 / 150 = 33 %. Meine Gewinnchance ist 40 % → mitgehen lohnt sich (call). Bei 25 % → aussteigen (fold). Ab 57 % → erhöhen (raise).

**Getestet:** `warmup.py` vergleicht Simulationen mit exakten Wahrscheinlichkeiten (z. B. zwei Würfel ergeben 7: simuliert 0.162, exakt 0.167). `tests.py` prüft z. B., dass ein schwaches Blatt gegen eine grosse Wette foldet.

**KI-Hilfe:** Selbst geschrieben, mit einer KI als Tutorin für Erklärungen. Später zweimal zur Übung neu gebaut.

---

## 2. Preflop-Tabelle (`preflop.json`)

**Was:** Eine Tabelle mit der Gewinnchance aller 169 möglichen Starthände.

**Warum:** Vor dem Flop ist Nachschlagen schneller und genauer als jedes Mal neu zu simulieren.

**Wie:** `precompute.py` simuliert jede Starthand einmal sehr oft (2000 bis 10000 Durchgänge) und speichert das Ergebnis. Der Schlüssel ist "hohe Karte, tiefe Karte, Art" (p = Paar, s = gleiche Farbe, o = verschiedene Farben).
*Beispiel:* "14,14,p" (zwei Asse) = 0.85. "14,13,s" (Ass-König gleiche Farbe) = 0.67. "7,2,o" = 0.33.

**Getestet:** `tests.py` prüft: 169 Einträge, AA ungefähr 0.85, 72o unter 0.40.

**KI-Hilfe:** Selbst geschrieben.

---

## 3. Opponent Tracking und Ranges

**Was:** Der Bot zählt, wie oft der Gegner nach dem Flop setzt. Setzt er selten (unter 50 %), gilt er als "vorsichtig" (`careful`). Wenn ein vorsichtiger Gegner dann setzt, rechnet der Bot so, als hätte der Gegner nur starke Hände (eine "Range").

**Warum:** Ein Gegner, der fast nie setzt, hat meistens etwas, wenn er doch setzt. Gegen zufällige Karten zu rechnen wäre dann zu optimistisch.

**Wie:** In der Simulation bekommt der Gegner nur Hände, die in der Preflop-Tabelle mindestens 0.50 haben (bei einer grossen Wette mindestens 0.55).
*Beispiel:* Ich habe Ass-Bube, der Flop ist König-7-2. Gegen zufällige Karten gewinne ich 53 %, gegen die starken Hände eines vorsichtigen Gegners nur 47 %.

**Getestet:** `tests.py` prüft, dass die Gewinnchance gegen starke Hände kleiner ist. In den Übungs-Kits hat die Version mit Ranges und Tracking die alte Version in jedem Test geschlagen.

**KI-Hilfe:** Selbst geschrieben.

---

## 4. raise_size (wie viel erhöhen)

**Was:** Entscheidet, wie viele Chips der Bot beim Erhöhen setzt.

**Warum:** Mit einer sehr guten Hand will ich, dass möglichst viel Geld in den Pot kommt.

**Wie:** Je höher die Gewinnchance, desto mehr: über 88 % all-in, über 78 % der ganze Pot, über 65 % der halbe Pot, sonst das Minimum. Der Übersetzer schneidet den Betrag immer auf die erlaubten Grenzen zu.
*Beispiel:* Pot 200, Gewinnchance 80 % → Erhöhung um 200.

**Getestet:** `tests.py` prüft alle vier Stufen. Im Sparring hat mein alter Bot (immer nur Minimum) gegen einen Gegner, der alles mitgeht, +59 Big Blinds pro 100 Hände gewonnen, der neue Bot +1515.

**KI-Hilfe:** Selbst geschrieben.

---

## 5. fast7.py (schnelle Handbewertung)

**Was:** Bewertet die beste 5-Karten-Hand aus 7 Karten, etwa 7- bis 10-mal schneller als mein erstes Programm (`evaluator.py`).

**Warum:** Mehr Tempo heisst mehr Simulationen pro Entscheidung im Zeitlimit: 500 statt 50. Das macht die Schätzung genauer.

**Wie:** Statt alle 21 möglichen 5er-Kombinationen durchzuprobieren, zählt es direkt, wie oft jeder Rang und jede Farbe vorkommt, und prüft dann von oben nach unten: Straight Flush, Vierling, Full House, Flush, Strasse usw.
*Beispiel:* 7 Karten mit drei Königen und zwei Siebenen → sofort "Full House, Könige über Siebenen".

**Getestet:** Auf 50'000 zufälligen Händen das gleiche Ergebnis wie das langsame, selbst geschriebene Original.

**KI-Hilfe:** Mit KI-Hilfe geschrieben, Zeile für Zeile durchgegangen. Das langsame Original habe ich selbst geschrieben.

---

## 6. Mehrere Gegner (`OPPONENTS`)

**Was:** Der Bot kann auch gegen mehrere Gegner gleichzeitig rechnen.

**Warum:** Am Cup ist unklar, ob heads-up oder an einem Tisch mit mehreren Bots gespielt wird.

**Wie:** In der Simulation bekommt jeder Gegner zufällige Karten. Ich gewinne nur, wenn ich den *besten* Gegner schlage.
*Beispiel:* Zwei Asse gewinnen gegen 1 Gegner 85 %, gegen 4 Gegner nur noch 56 %.

**Getestet:** `tests.py` prüft, dass AA gegen 5 Gegner deutlich weniger gewinnt. Im Sparring am 5er-Tisch war der Bot klar im Plus.

**KI-Hilfe:** Mit KI-Hilfe geschrieben, Zeile für Zeile durchgegangen.

---

## 7. active-opponents

**Was:** Am Tisch rechnet der Bot nur gegen die Gegner, die noch nicht ausgestiegen sind.

**Warum:** Wenn 3 von 4 Gegnern gefoldet haben, ist meine Hand viel stärker, als wenn ich gegen alle 4 rechne.

**Wie:** Die Funktion `opponents_in_hand` nimmt die Zahl der Gegner, die noch dabei sind, mindestens 1 und höchstens so viele wie Plätze am Tisch. Heads-up kommt immer 1 heraus. Ausschalten mit `ACTIVE_OPPONENTS = False`.
*Beispiel:* Tisch mit 4 Gegnern, 2 haben gefoldet → der Bot rechnet gegen 2.

**Getestet:** 5 Tests in `tests.py`. Heads-up 400 Hände alt gegen neu: jede Hand gleich. Am 5er-Tisch: +473 statt +394 Big Blinds pro 100 Hände und schneller (52 statt 64 ms pro Entscheidung).

**KI-Hilfe:** Von der KI (Claude) geschrieben, nach meinem Auftrag. Ich habe entschieden, es auf main zu nehmen.

---

## 8. Die "locker"-Zahlen

**Was:** Der Bot erhöht etwas früher: ab 52 % statt 60 % (niemand hat gesetzt) und ab 57 % statt 65 % (jemand hat gesetzt). Auch die Grössen kommen früher (halber Pot ab 65 %, Pot ab 78 %, all-in ab 88 %).

**Warum:** Im Sparring hat eine "lockere" Kopie meines Bots meinen Bot zweimal geschlagen.

**Wie:** Nur Zahlen in `config.py`, kein neuer Code. Die alten Werte stehen als Kommentar daneben.
*Beispiel:* Gewinnchance 55 %, niemand hat gesetzt: früher check, jetzt raise.

**Getestet:** Gegen ein gemischtes Feld +355 statt +299 Big Blinds pro 100 Hände (Unterschied +56 ± 34), gegen keinen Gegnertyp schlechter. Am 5er-Tisch nicht schlechter (+501 statt +473).

**KI-Hilfe:** Die Tests hat die KI gebaut und ausgewertet. Die Entscheidung habe ich nach einer festen Regel getroffen: nur auf main, wenn nicht schlechter.

---

## 9. Push/Fold (kurze Stacks)

**Was:** Eine Tabelle für sehr wenige Chips (2 bis 25 Big Blinds): entweder alles setzen (push) oder aussteigen (fold).

**Warum:** Mit wenig Chips ist ein normales Erhöhen sinnlos. Alles oder nichts ist dann die beste Strategie.

**Wie:** Die Tabelle ist ein Spieltheorie-Gleichgewicht. Beide Spieler passen ihre Strategie immer wieder an die beste Antwort des anderen an, bis keiner sich mehr verbessern kann.
*Beispiel:* Bei 10 Big Blinds: Asse → push, 7-2 → fold.

**Getestet:** `tests.py` prüft 4 Fälle. Im Test bei 10 Big Blinds besser als der normale Bot in 2 von 3 Läufen, aber schlechter gegen einen sehr aggressiven Gegner. Darum standardmässig aus (`USE_PUSHFOLD = False`), der Übersetzer müsste es aufrufen.

**KI-Hilfe:** Mit KI-Hilfe geschrieben, Zeile für Zeile durchgegangen.

---

## 10. Survival-Modus

**Was:** Ein Schalter (`SURVIVAL = True`), mit dem der Bot nie all-in geht.

**Warum:** Für ein Turnier, in dem man ausscheidet, wenn man alles verliert. Am Cup ist es ein Cash-Format, darum ist der Schalter aus.

**Wie:** `raise_size` gibt statt all-in höchstens den ganzen Pot zurück.
*Beispiel:* Gewinnchance 95 %, Pot 20 → normal all-in, im Survival-Modus 20.

**Getestet:** `tests.py` prüft beide Fälle.

**KI-Hilfe:** Mit KI-Hilfe geschrieben, Zeile für Zeile durchgegangen.

---

## 11. sparring.py (das Testwerkzeug)

**Was:** Ein Simulator: Mein Bot spielt tausende Hände gegen verschiedene Test-Gegner, heads-up oder am 5er-Tisch.

**Warum:** Um Änderungen fair zu vergleichen, bevor sie auf main kommen.

**Wie:** Jedes Kartenset wird zweimal gespielt, das zweite Mal mit getauschten Plätzen und Karten. So zählt Glück weniger. Das Ergebnis kommt in "Big Blinds pro 100 Hände", mit einem 95-%-Unsicherheitsbereich (±). Ein "Wächter" zählt Abstürze, ungültige Züge und Denkzeit.
*Beispiel:* Mein Bot gegen eine Kopie von sich selbst ergibt ungefähr 0. So sehe ich, dass der Test fair ist.

**Getestet:** Die Kontrolle (Kopie gegen Kopie) ergab immer etwa 0. Die Chips gehen in jeder Hand genau auf.

**KI-Hilfe:** Von der KI (Claude) geschrieben. Es ist nur ein Testwerkzeug, der Bot benutzt es nicht.

---

## 12. Mix-Sizes (gemischte Einsatzgrössen)

**Was:** Bei einer mittelstarken Hand (Gewinnchance zwischen 65 % und 78 %) wählt der Bot zufällig: halber Pot oder ganzer Pot.

**Warum:** Wenn der Bot immer gleich viel setzt, kann ein Gegner an der Grösse ablesen, wie stark meine Hand ist. Zudem: Gegner, die fast alles mitgehen, zahlen so öfter den ganzen Pot.

**Wie:** Ein Schalter in `config.py` (`MIX_SIZES = True`). In `raise_size` wählt `random.choice([pot // 2, pot])` eine der beiden Grössen, 50 zu 50. Ausschalten mit `MIX_SIZES = False`, dann wieder immer der halbe Pot.
*Beispiel:* Pot 200, Gewinnchance 70 % → mal Erhöhung um 100, mal um 200.

**Getestet:** `tests.py` prüft, dass beide Grössen vorkommen. Im Sparring gegen das Feld, mit denselben Karten: +383 statt +362 Big Blinds pro 100 Hände (Unterschied +21 ± 16). Am meisten bringt es gegen einfache Bots, die viel callen. Gegen keinen Gegnertyp messbar schlechter. Kontrolllauf am 5er-Tisch: keine Abstürze, keine ungültigen Züge.

**KI-Hilfe:** Die Idee und der Auftrag kamen von mir. Die KI (Claude) hat die 3 Zeilen Code und die Tests geschrieben, ich habe sie durchgegangen.

---

## 5 Fragen, die eine Jury stellen könnte

**1. Warum Monte Carlo und nicht exakt rechnen?**
Exakt müsste man alle möglichen Karten der Gegner und des Tischs durchgehen, das sind sehr viele. Mit 500 Zufallsdurchgängen ist der Fehler etwa 2 Prozentpunkte, das reicht für gute Entscheidungen und passt ins Zeitlimit.

**2. Was sind Pot Odds?**
Der Anteil, den ich zum Pot beitrage: "was ich zahle ÷ Pot nach meiner Zahlung". Wenn meine Gewinnchance grösser ist, gewinne ich auf lange Sicht mehr, als ich zahle.

**3. Blufft dein Bot?**
Nein. Ich habe Bluffen getestet, es hat keine klare Verbesserung gebracht. Darum ist es nicht drin. Der Bot gewinnt vor allem gegen schwächere Bots, indem er mit guten Händen gross setzt.

**4. Woher weisst du, dass eine Änderung wirklich besser ist?**
Ich lasse alte und neue Version im Sparring tausende Hände gegen dieselben Gegner spielen, mit denselben Karten. Ich nehme eine Änderung nur, wenn der Unterschied grösser ist als die Unsicherheit (±) und sie gegen keinen Gegnertyp schlechter ist.

**5. Was hast du selbst gemacht und was die KI?**
Den Kern (Monte Carlo, decide, Preflop-Tabelle, Tracking, Ranges, raise_size) habe ich selbst geschrieben und zweimal neu gebaut. Mit KI-Hilfe entstanden die schnelle Handbewertung, mehrere Gegner, Push/Fold, Survival, die Tests und das Sparring. Ich habe alles Zeile für Zeile durchgegangen und kann jeden Teil erklären.
