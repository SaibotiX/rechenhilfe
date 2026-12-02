<a id="kurz"></a>

*Anleitung · Taschenrechner mit CAS, 1. und 2. Generation*

# mathe.tns

*Aufspielen, einrichten, rechnen – Schritt für Schritt, ohne Vorkenntnisse.*

**Was ist das?** `mathe.tns` ist eine einzige Datei für deinen Taschenrechner: rund 280 Rechenfunktionen für die Schulmathematik und einführende höhere Mathematik und ein deutsches Menü, das dich durch Eingabe und Ergebnis führt. Gedacht ist sie zum **Nachprüfen**: Du rechnest mit der Hand, der Rechner zeigt dir, ob dein Ergebnis stimmt.

## Kurzanleitung – das Ganze in neun Schritten

1. **Generation feststellen:** [⌂on] [5] [4] zeigt die Softwareversion. 4.5 oder niedriger = 1. Generation, 5.x oder 6.x = 2. Generation. (→ Kapitel 1)
2. **Datei übertragen:** Rechner einschalten, per USB-Kabel an den PC. Windows oder macOS: die Computer-Software des Herstellers. Linux + 2. Generation: einmalig die USB-Regel einrichten (ein Terminal-Befehl, Abschnitt 2.2), dann WebTILP in Chrome. Linux + 1. Generation: TiLP. Ziel am Rechner: Ordner `MyLib`. (→ Kapitel 2)
3. **Datei öffnen:** [⌂on] [2], Ordner `MyLib` markieren, [enter], **mathe** markieren, [enter]. (Nicht dort? Abschnitt 2.6)
4. **Warten,** bis **MATHE - fertig eingerichtet** dasteht: Die Datei baut ihre Funktionen ein und prüft sich selbst. (→ Kapitel 3)
5. **Speichern:** [ctrl] [S]. Sonst beginnt die Einrichtung beim nächsten Öffnen von vorn.
6. **Rechnen mit Menü:** [enter] öffnet das Hauptmenü. Menü-Kapitel und Funktion wählen, Werte eintippen – die gesuchte Größe als `x` –, [enter]. (→ Kapitel 4)
7. **Rechnen ohne Menü:** [doc▾] [4] [3] (Einfügen > Calculator), `zinseszins(2000,0.06,6,x)` tippen, [enter]. Zurück zum Menü: [ctrl] [◂]. (→ Kapitel 5)
8. **In allen Dokumenten:** Datei in `MyLib`, [doc▾] [6] (Bibliotheken aktualisieren), dann überall `mathe\zinseszins(2000,0.06,6,x)`. (→ Kapitel 6)
9. **Zeigt der Selbsttest Fehler:** Bericht lesen – er nennt die betroffenen Funktionen; die übrigen kannst du benutzen. (→ Abschnitt 3.4)

> **Achtung – Bitte zuerst lesen**
>
> **Diese Datei wurde nicht auf einem echten Rechner getestet.** Geprüft wurde sie am PC, mit einem Emulator, der das dokumentierte Verhalten des Rechners nachbildet. Auch die Tastenfolgen dieser Anleitung folgen den Handbüchern und sind nicht am Gerät ausprobiert. Der eingebaute Selbsttest (Schritt 4) ist der erste Test auf einem echten Gerät. **Schaden kann die Datei nach allem, was bekannt ist, nicht:** Schlimmstenfalls rechnet eine Funktion falsch oder gar nicht – das zeigt der Selbsttest – oder der Rechner hängt und muss neu gestartet werden (Abschnitt 8.4). Deine anderen Dokumente verändert sie nicht. Mehr dazu in Kapitel 9.

Stand: Dezember 2026

## Inhalt

- [1 Was du brauchst – und welche Generation du hast](#k1)
- [2 Datei auf den Rechner bringen](#k2)
  - [Route A – Linux und 2. Generation: WebTILP in Chrome](#k2a)
  - [Route B – Linux und 1. Generation: TiLP](#k2b)
  - [Route C – Windows oder macOS: Software des Herstellers](#k2c)
  - [Route D – von einem anderen Rechner per Kabel](#k2d)
- [3 Erster Start: einrichten, testen, speichern](#k3)
  - [Wenn der Bericht Fehler zeigt](#k34)
- [4 Rechnen mit dem Menü](#k4)
  - [Beispiel 1: Zinseszins](#k42)
  - [Beispiel 2: Dreieck](#k43)
  - [Beispiel 3: Stammfunktion durch Ableiten prüfen](#k44)
- [5 Direkt im Calculator rechnen](#k5)
  - [Sonderzeichen eintippen](#k53)
- [6 In allen Dokumenten verwenden (Bibliothek)](#k6)
- [7 Wichtige Regeln und typische Stolpersteine](#k7)
- [8 Wenn etwas nicht klappt](#k8)
- [9 Ehrlicher Stand: was geprüft ist und was nicht](#k9)
- [A Anhang: Kurzreferenz der Tasten](#kb)

### So liest du diese Anleitung

- [ctrl] [S] – Tasten, so wie sie am Rechner aufgedruckt sind. Mehrere Tasten hintereinander drückst du nacheinander; [ctrl] und [⇧shift] drückst du vorher kurz und lässt sie wieder los.
- [Strg]+[C] – Tasten der PC-Tastatur; „+“ heißt: gleichzeitig drücken.
- **Bibliotheken aktualisieren** – Text, der so am Bildschirm steht (Menüpunkt, Meldung, Schaltfläche).
- `zinseszins(2000,0.06,6,x)` – Das tippst du ein – Zeichen für Zeichen.
- **Du siehst** / **Sonst** – Nach jedem Schritt: was am Bildschirm erscheinen soll – und was du tust, wenn etwas anderes erscheint.
- *offiziell* – Weg, den der Hersteller des Rechners selbst beschreibt.
- *Community-Werkzeug* – Programm von Freiwilligen, nicht vom Hersteller. Kostenlos, ohne Gewähr.
- *ungetestet* – Nicht am Gerät ausprobiert oder nirgends belegt.

Die Tasten [▴] [▾] [◂] [▸] sind die Ränder des Touchpads, [Klick] ist seine Mitte. Alle Tasten mit ihren Aufgaben findest du in Anhang A.

<a id="k1"></a>

# 1 Was du brauchst – und welche Generation du hast

## 1.1 Das brauchst du

- **Deinen Rechner** mit CAS: einen Rechner der 1. Generation (Betriebssystem bis 4.5) oder der 2. Generation (Betriebssystem 5 oder 6). Der Akku sollte geladen sein.
- **Das USB-Kabel aus der Schachtel**: großer Stecker (USB-A) für den PC, kleiner Stecker (Mini-B) für den Rechner. Die Buchse sitzt an der Oberkante des Rechners. Hat dein Laptop nur USB-C, brauchst du einen Adapter.
- **Einen PC**: Linux mit Google Chrome genügt. Ein Windows- oder Mac-Rechner geht auch – dafür gibt es die Computer-Software des Herstellers.
- **Die Datei** `mathe.tns`. Der Bau des Projekts legt sie in den Ordner des Projekts auf deinem PC – im Folgenden **Projektordner** –, direkt neben `ANLEITUNG.pdf`. Die Hilfsdatei `linux-usb-regel.sh` (Abschnitt 2.2) liegt im Projektordner unter `docs/anleitung`.
- **Dein PC-Passwort** – das, mit dem du dich am PC anmeldest. Linux fragt einmal danach, wenn du die Verbindung zum Rechner einrichtest (Abschnitt 2.2 oder 2.3).
- **Etwas Geduld beim ersten Mal**: Der Rechner richtet die Datei nach dem ersten Öffnen selbst ein. Das dauert voraussichtlich einige Minuten.

## 1.2 Welche Generation habe ich?

Es gibt zwei Generationen, die sich von außen ähneln. Verlässlich ist die Softwareversion, die der Rechner selbst anzeigt.

1. Drücke [⌂on].

   **Du siehst:** den Startbildschirm mit den Symbolen der Anwendungen und einer nummerierten Liste.

   **Sonst:** Bleibt der Bildschirm dunkel: Rechner laden (USB-Kabel an PC oder Ladegerät) und [⌂on] mindestens 4 Sekunden halten – so weckt man laut Handbuch einen Rechner aus dem Tiefschlaf („Deep Sleep“).

2. Drücke [5] und dann [4] (**Einstellungen** > **Status**).

   **Du siehst:** den Bildschirm **Handheldstatus** mit Akkustand, Softwareversion und freiem Speicher.

   **Sonst:** Du bist in einem geöffneten Dokument gelandet? Dann führt [doc▾] [7] [4] (**Einstellungen & Status** > **Status**) zum selben Bildschirm.

3. Lies die **Softwareversion** ab und notiere sie (zum Beispiel 4.5.5 oder 6.2.0).

4. Wenn du es genau wissen willst: Gehe mit [tab] auf **Über** und drücke [enter].

   **Du siehst:** Handheldtyp, Betriebssystem-Version und Produkt-ID.

5. Schließe die Fenster mit [enter] (**OK**) oder [esc].

| Softwareversion | Dein Rechner | Übertragung unter Linux |
|---|---|---|
| 3.x bis 4.5.x | 1. Generation | Route B (TiLP) |
| 5.x oder 6.x | 2. Generation | Route A (WebTILP) |

Die Zuordnung folgt aus den Handbüchern: Das Handbuch für Version 4.5 ist das letzte für die 1. Generation; Rechner der 2. Generation laufen mit Version 5.0 oder neuer.

## 1.3 Warum das wichtig ist

- **Die Übertragung läuft über verschiedene Programme.** TiLP kann nur die 1. Generation; die Web-Anwendung des Herstellers kann nur die 2. Generation (Kapitel 2).
- **Einige Namen am Bildschirm unterscheiden sich.** Der Dateibrowser heißt am Startbildschirm der 1. Generation **Eigene Dateien**, bei der 2. Generation **Durchsuchen**. Die Taste ist dieselbe: [2].
- **Ein gemeinsames Dokument gibt es nicht immer.** Ob sich eine Datei, die ein Rechner der 2. Generation gespeichert hat, auf einem der 1. Generation öffnen lässt, ist nicht belegt (Abschnitt 2.5).
- **Im Bericht.** Der Bericht des Selbsttests nennt die Generation als **Gen. 1** oder **Gen. 2** (Abschnitt 9.3).

> **Tipp**
>
> Die Tastentabellen in den Handbüchern sind für beide Generationen gleich; daher ist anzunehmen, dass auch die Tasten gleich beschriftet sind (ausdrücklich steht das nirgends). Was in dieser Anleitung nur für eine Generation gilt, ist ausdrücklich so gekennzeichnet.

<a id="k2"></a>

# 2 Datei auf den Rechner bringen

Die Datei `mathe.tns` muss vom PC auf den Rechner. Der Hersteller bietet dafür nur Programme für Windows, macOS und ChromeOS an, für Linux nicht. Unter Linux helfen freie Werkzeuge von Freiwilligen.

| Dein PC | Dein Rechner | Nimm | Einstufung |
|---|---|---|---|
| Linux | 2. Generation | **Route A**: WebTILP in Chrome | *Community-Werkzeug* · *ungetestet* |
| Linux | 1. Generation | **Route B**: TiLP | *Community-Werkzeug* · *ungetestet* |
| Windows, macOS | beide | **Route C**: Software des Herstellers | *offiziell* |
| keiner – aber jemand hat die Datei schon am Rechner | beide | **Route D**: Rechner zu Rechner | *offiziell* |

„Ungetestet“ heißt hier: Keine der Routen wurde mit einem echten Rechner durchgespielt. Die Schritte stammen aus den Anleitungen und dem Programmcode der Werkzeuge. Klappt Route A oder B nicht, ist Route C der sichere Weg.

## 2.1 Vorher: Kabel und Zielordner

- **Kabel:** Nimm das Kabel aus der Schachtel und stecke es direkt in den PC, nicht in einen USB-Verteiler. Ein reines Ladekabel ohne Datenleitungen lädt den Rechner, der PC sieht ihn aber nicht.
- **Rechner einschalten** und auf dem Startbildschirm lassen ([⌂on]).

> **Wohin mit der Datei?**
>
> **Für das Menü und zum Rechnen in der Datei selbst ist der Ordner egal** – es genügt, die Datei am Rechner zu öffnen.
>
> **Nur wenn du die Funktionen in allen Dokumenten verwenden willst** (Kapitel 6), muss die Datei im Ordner `MyLib` liegen. Bietet dein Übertragungsprogramm einen Zielordner an, nimm gleich `MyLib`. Wenn nicht: Du kannst sie später am Rechner dorthin kopieren (Abschnitt 6.1).
>
> **Der Name muss `mathe` bleiben.** Nicht umbenennen. Nennt der Rechner die Datei `mathe(2)`, weil es schon eine gibt: beide Dateien löschen ([⌂on] [2], Datei markieren, [del], **Ja** mit [enter] – siehe 8.5), dann noch einmal übertragen.

<a id="k2a"></a>

## 2.2 Route A – Linux und 2. Generation: WebTILP in Chrome

*Einstufung: Community-Werkzeug · ungetestet*

WebTILP ist eine Webseite, die über Chrome direkt mit dem Rechner spricht; installiert wird kein Programm – nur einmal eine kleine Linux-Einstellung (unten, ein Befehl). Die Seite bezeichnet sich selbst als „Version 1 Beta“. Sie ist ein freies, gepflegtes Werkzeug und kennt beide Rechnergenerationen. Ein Bericht, dass sie mit einem Rechner der 2. Generation unter Linux funktioniert oder nicht funktioniert, ist nicht bekannt.

### Einmalig: Chrome den Zugriff auf den Rechner erlauben

Linux lässt normale Programme nicht ohne Weiteres an USB-Geräte. Eine kleine Regel („udev-Regel“) ändert das für den Rechner. Sie ist für jede Linux-Route nötig, die über Chrome läuft, und muss nur einmal eingerichtet werden.

1. Öffne ein Terminal (im Anwendungsmenü **Terminal** suchen).

2. Markiere den ganzen grauen Block unten im PDF mit der Maus und kopiere ihn ([Strg]+[C]). Füge ihn im Terminal mit [Strg]+[Umschalt]+[V] ein – oder mit Rechtsklick > **Paste** (deutsch: **Einfügen**). [Strg]+[V] allein fügt im Terminal nichts ein. Drücke dann die Eingabetaste.

   ```bash
   sudo tee /etc/udev/rules.d/69-rechner-usb.rules >/dev/null <<'EOF'
   # Rechner 1. Generation
   SUBSYSTEM=="usb", ATTR{idVendor}=="0451", ATTR{idProduct}=="e012", ENV{ID_PDA}="1"
   # Rechner 2. Generation
   SUBSYSTEM=="usb", ATTR{idVendor}=="0451", ATTR{idProduct}=="e022", ENV{ID_PDA}="1"
   EOF
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```

   **Du siehst:** die Frage nach deinem Passwort (`[sudo] password for …`). Tippe das Passwort, mit dem du dich am PC anmeldest – beim Tippen erscheinen Sternchen –, und drücke die Eingabetaste. Danach steht wieder die Eingabezeile da, ohne Fehlermeldung.

   **Sonst:** Beim Kopieren aus dem PDF können Zeilen verrutschen. Dann nimm die fertige Datei `linux-usb-regel.sh` aus dem Projektordner (Unterordner `docs/anleitung`): Öffne diesen Ordner im Dateimanager, klicke mit der rechten Maustaste auf eine freie Stelle, wähle **Open in Terminal** (deutsch: **Im Terminal öffnen**) und tippe `bash linux-usb-regel.sh`.

3. Stecke den Rechner ab und wieder an.

4. Prüfe, ob der PC den Rechner sieht:

   ```bash
   lsusb | grep -i 0451
   ```

   **Du siehst:** eine Zeile mit `0451:e022` (2. Generation) oder `0451:e012` (1. Generation).

   **Sonst:** Keine Zeile heißt: Kabel oder Anschluss, nicht die Software. Rechner einschalten, anderes Kabel (Ladekabel?), anderen USB-Anschluss ohne Verteiler probieren. Andere Nutzer berichten, dass ein USB-2-Anschluss manchmal besser geht (Hinweis aus der Community).

### Übertragen

WebTILP beschriftet sich in der Sprache von Chrome. Hier steht zuerst die englische Beschriftung, die deutsche jeweils in Klammern dahinter. Alle Namen sind dem Programmcode und der Übersetzungsdatei der Seite entnommen.

1. Öffne in Google Chrome die Adresse `https://web.tilp.info`.

   **Du siehst:** die Seite „WebTILP“ mit der Schaltfläche **Connect Calculator** (**Rechner verbinden**).

   **Sonst:** Meldet die Seite, WebUSB sei nicht verfügbar: Du bist nicht in Google Chrome (Firefox kann das nicht).

2. Klicke auf **Connect Calculator** (**Rechner verbinden**).

   **Du siehst:** ein kleines Fenster von Chrome mit einer Geräteliste.

3. Klicke in der Liste auf deinen Rechner (der Eintrag mit dem Namen des Rechners) und dann auf **Connect** (**Verbinden**).

   **Sonst:** Leere Liste oder eine Meldung, dass der Zugriff verweigert wurde („Access denied“): Regel von oben einrichten, Rechner ab- und anstecken, andere Chrome-Tabs und Programme schließen, die den Rechner benutzen. Details zeigt Chrome unter `chrome://device-log`.

4. Klicke im Bereich **Calculator Variables** (**Rechnervariablen**) auf **Refresh List** (**Liste aktualisieren**).

   **Du siehst:** die Ordner des Rechners, darunter `MyLib`.

5. Ziehe `mathe.tns` aus dem Dateimanager auf die Zeile `MyLib`.

   **Sonst:** Zweiter Weg: Datei im Feld **Drop files to send** (**Dateien zum Senden hierher ziehen**) ablegen, **Send Selected Files** (**Ausgewählte Dateien senden**) klicken, im Fenster **Transfer Options** (**Transferoptionen**) in der Spalte **Folder** (**Ordner**) `MyLib` wählen und **Start Transfer** (**Übertragung starten**) klicken. Wie die Ordnerwahl bei diesem Rechner genau aussieht, ist nur aus dem Programmcode bekannt. Lässt sich kein Ordner wählen: trotzdem senden. Die Datei landet dann an anderer Stelle – das macht nichts (Kasten in 2.1).

6. Klicke noch einmal auf **Refresh List** (**Liste aktualisieren**).

   **Du siehst:** `mathe` in der Liste. Jetzt kannst du das Kabel abziehen.

> **Wenn es anders aussieht**
>
> **Die Seite hängt oder bricht ab.** Rat aus den Hinweisen der Seite: Kabel abziehen, Seite neu laden, neu verbinden.
>
> **Es geht auch nach mehreren Versuchen nicht.** Nimm Route C an einem Windows- oder Mac-Rechner.

<a id="k2b"></a>

## 2.3 Route B – Linux und 1. Generation: TiLP

*Einstufung: Community-Werkzeug · ungetestet*

TiLP ist ein seit vielen Jahren verbreitetes freies Programm für Grafikrechner und in Ubuntu, Debian und davon abgeleiteten Linux-Systemen als Paket vorhanden. Es kann die 1. Generation, **nicht** aber die 2. Generation. Die nötige USB-Regel bringt das Paket selbst mit.

1. Öffne ein Terminal (im Anwendungsmenü **Terminal** suchen), tippe diese Zeile ab – oder kopiere sie und füge sie mit [Strg]+[Umschalt]+[V] ein – und drücke die Eingabetaste:

   ```bash
   sudo apt install tilp2
   ```

   **Du siehst:** die Frage nach deinem PC-Passwort (beim Tippen erscheinen Sternchen; Eingabetaste). Dann listet das Terminal die Pakete auf, die dazukommen, und fragt `Do you want to continue? [Y/n]` – drücke die Eingabetaste. Die Installation läuft durch, am Ende steht wieder die Eingabezeile da.

2. Stecke den Rechner ab und wieder an, schalte ihn ein.

3. Starte TiLP: im Anwendungsmenü **TILP** suchen (oder im Terminal `tilp` eingeben).

   **Du siehst:** ein Fenster mit zwei Hälften: **Calculator files** (**Taschenrechnerdateien**) und **Computer files** (**Computer-Dateien**).

4. Falls TiLP den Rechner nicht von selbst findet: Menü **File** > **Change Device** (**Datei** > **Gerät ändern**), dort bei **Cable** (**Kabel**) `DirectLink` und bei **Calc** (**Taschenrechner**) den Eintrag deiner Rechnerfamilie einstellen.

5. Klicke in der Werkzeugleiste auf **Dirlist**.

   **Du siehst:** unter **Calculator files** die Ordner des Rechners, darunter `MyLib`.

   **Sonst:** Fehlermeldung statt Liste: Rechner eingeschaltet? Mit **Ready ?** (**Bereit?**) prüfen, Kabel neu stecken, TiLP neu starten.

6. Gehe in **Computer files** zu dem Ordner mit `mathe.tns` und ziehe die Datei mit der Maus auf den Ordner `MyLib` in **Calculator files**.

   **Sonst:** Die Meldung **You have to drag&drop to a target folder!** heißt: Du hast die Datei neben einen Ordner fallen lassen. Bei diesem Rechner muss sie genau auf einem Ordner landen.

7. Klicke noch einmal auf **Dirlist**.

   **Du siehst:** `mathe` im Ordner `MyLib`.

TiLP richtet seine Sprache nach dem System. Hier steht zuerst die englische Beschriftung, die deutsche in Klammern. Die Bezeichnungen sind dem Programmpaket `tilp2` entnommen (Version 1.19).

**Ausweichroute:** WebTILP aus Route A kennt auch die 1. Generation (USB-Kennung `0451:e012`). Die udev-Regel ist dafür schon da, sobald `tilp2` installiert ist.

<a id="k2c"></a>

## 2.4 Route C – Windows oder macOS: Software des Herstellers

### C1 – Computer-Software des Herstellers (beide Generationen)

*Einstufung: offiziell*

Der Hersteller bietet für Windows und macOS eine Computer-Software zu seinen Rechnern an, zum Teil auch als zeitlich begrenzte Testversion. Sie arbeitet mit beiden Rechnergenerationen und kann eine Datei in einen bestimmten Ordner des Rechners legen. Die Menünamen unten stammen aus ihrem Handbuch; je nach Version können sie leicht abweichen.

1. Installiere die Software und schließe den Rechner mit dem USB-Kabel an.

2. Gehe im Arbeitsbereich **Dokumente** im Fensterbereich **Computer** zu dem Ordner mit `mathe.tns` und klicke die Datei an.

3. Wähle **Datei** > **Auf Handheld speichern**.

   **Du siehst:** das Dialogfeld **Auf Handheld speichern**.

4. Doppelklicke auf den Namen deines Rechners, öffne den Ordner `MyLib` und klicke auf **Speichern**.

### C2 – Web-Anwendung des Herstellers im Browser (nur 2. Generation)

*Einstufung: offiziell*

Für die 2. Generation bietet der Hersteller außerdem eine Web-Anwendung an; die Adresse steht auf seiner Webseite. Sie läuft in Chrome unter Windows 11, macOS und ChromeOS (also auch auf einem Chromebook). Unter Linux verweigert sie den Start („Unsupported Device“), die 1. Generation kennt sie nicht. Sie legt Dateien immer in die oberste Ebene des Dateibrowsers, nie in einen Unterordner.

1. Öffne die Web-Anwendung in Chrome, stimme den Bedingungen zu und schließe den Rechner an.

2. Klicke auf **CONNECT TO CALCULATOR**, im Fenster auf den Namen deines Rechners und auf **Connect**.

   **Du siehst:** die Startseite mit vier Möglichkeiten, darunter **Transfer File**.

3. Gehe auf **Transfer File**, dann **TO CALCULATOR**, dann **FROM COMPUTER** und wähle `mathe.tns`.

   **Du siehst:** am PC die Liste **Files Sent**, am Rechner eine Frage mit **Open**, **Go To** und **OK**. **Open** öffnet die Datei sofort – weiter mit Kapitel 3.

<a id="k2d"></a>

## 2.5 Route D – von einem anderen Rechner per Kabel

*Einstufung: offiziell*

Hat jemand anderes `mathe.tns` schon auf dem Rechner, geht es ohne PC. Ihr braucht ein Kabel mit zwei kleinen Mini-USB-Steckern; laut den Handbüchern beider Generationen liegt es jedem Rechner bei („Standard-Mini-B-auf-Mini-B-USB-Kabel“). Ein Rechner der 1. Generation braucht dafür Betriebssystem 4.5.1 oder neuer, wenn der andere Rechner zur 2. Generation gehört.

1. Verbindet beide Rechner mit dem Kabel. Der Empfänger muss nichts tun.

2. Am sendenden Rechner: [⌂on] [2], mit [▴] [▾] die Datei **mathe** markieren.

3. Am sendenden Rechner: [doc▾] [1] [6] (**Datei** > **Senden**).

   **Du siehst:** einen Fortschrittsbalken und danach eine Meldung der Art „… übertragen als …“.

   **Sonst:** Nennt die Meldung einen neuen Namen wie `mathe(2)`, gab es beim Empfänger schon eine Datei `mathe`: am Empfänger beide Dateien löschen ([⌂on] [2], Datei markieren, [del], **Ja** – siehe 8.5), dann noch einmal senden.

Die Datei behält dabei ihren Ordner (aus `MyLib` gesendet, landet sie in `MyLib`) – so lassen sich die Meldungstexte im Handbuch lesen; ausdrücklich steht es nirgends. Ob sich eine Datei, die auf einem Rechner der 2. Generation gespeichert wurde, auf einem der 1. Generation öffnen lässt, ist nicht belegt. Am sichersten gebt ihr die ursprüngliche, noch nie geöffnete `mathe.tns` weiter.

## 2.6 Hat es geklappt?

1. Drücke am Rechner [⌂on] und dann [2].

   **Du siehst:** den Dateibrowser (in der 1. Generation heißt er **Eigene Dateien**, in der 2. Generation **Durchsuchen**) mit deinen Ordnern, darunter `MyLib`.

2. Suche **mathe** – in der obersten Ebene oder im Ordner `MyLib` (Ordner markieren, [enter] öffnet ihn).

   **Sonst:** Nicht zu finden: [menu] [7] klappt alle Ordner auf. Fehlt die Datei wirklich, war die Übertragung nicht erfolgreich – noch einmal von vorn.

<a id="k3"></a>

# 3 Erster Start: einrichten, testen, speichern

Beim ersten Öffnen baut die Datei alle Funktionen in sich selbst ein und rechnet danach eine Reihe von Prüfaufgaben durch. Du musst nur warten und am Ende speichern.

> **Zu den Bildern in dieser Ausgabe**
>
> Die Bildschirmbilder wurden am PC mit einer **Probe-Datei** erzeugt, die nur wenige Funktionen enthält – dieselben Fassungen wie in deiner Datei. Zahlen wie „7 Funktionen“ oder „16 von 16“ und die kurze Liste der Menü-Kapitel im Hauptmenü sind deshalb kleiner als in deiner Datei. Bedienung, Bildschirmtexte und der Aufbau der Seiten sind dieselben.

## 3.1 Datei öffnen

1. Drücke [⌂on] und dann [2].

   **Du siehst:** den Dateibrowser (1. Generation: **Eigene Dateien**, 2. Generation: **Durchsuchen**).

2. Markiere mit [▾] die Datei **mathe**. Liegt sie in `MyLib`: erst den Ordner markieren und mit [enter] öffnen.

3. Drücke [enter].

   **Du siehst:** kurz **Einen Moment ...**, dann die Seite **MATHE - Einrichtung**.

   **Sonst:** Fragt der Rechner, ob ein anderes geöffnetes Dokument gespeichert werden soll: wähle **Ja**, wenn du darin etwas behalten willst, sonst **Nein**. Bleibt **Einen Moment ...** länger als zehn Sekunden stehen: [enter] drücken (so steht es auch am Bildschirm). Erscheint eine Fehlermeldung oder eine leere Seite: Kapitel 8.

## 3.2 Was jetzt von selbst passiert

![Seite MATHE - Einrichtung mit Fortschrittsbalken](img/installation.png)

*Bild:* **Schritt 1 von 2: Installieren.** Der Balken füllt sich, rechts zählt die Anzeige die eingebauten Funktionen. (Darstellung am PC nachgebildet)

![Seite MATHE - Selbsttest mit Fortschrittsbalken](img/selbsttest.png)

*Bild:* **Schritt 2 von 2: Selbsttest.** Jede Funktion rechnet Prüfaufgaben, deren Ergebnis bekannt ist. (Darstellung am PC nachgebildet)

1. Warte und drücke nichts, solange **Bitte warten, nichts drücken.** dasteht.

   **Du siehst:** den Balken wachsen. Wie lange das auf einem echten Rechner dauert, ist nicht gemessen – die Datei selbst kündigt „einige Minuten“ an. Solange sich der Zähler bewegt, ist alles in Ordnung.

   **Sonst:** Steht dort „**Bitte enter immer wieder drücken, bis der Balken voll ist.**“, dann tu genau das. Die Datei hat dann bemerkt, dass ihr Zeitgeber auf deinem Gerät nicht läuft, und arbeitet bei jedem Tastendruck ein Stück weiter. Wird der Bildschirm dunkel: Laut Handbuch schaltet sich der Rechner nach drei Minuten ohne Tastendruck selbst aus; [⌂on] schaltet ihn wieder ein und kehrt zum Dokument zurück. Ob die Einrichtung dann von selbst weiterläuft, ist nicht bekannt – sonst [enter] drücken. Bewegt sich der Zähler länger als 5 Minuten nicht mehr und hilft [enter] nicht: Abschnitt 8.4.

2. Warte auch den Selbsttest ab (**MATHE - Selbsttest**).

   **Du siehst:** am Ende die Seite **MATHE - fertig eingerichtet**.

   **Sonst:** Heißt die Seite **MATHE - bitte lesen**, hat etwas nicht gepasst: weiter mit Abschnitt 3.4 – aber vorher trotzdem speichern (Abschnitt 3.3).

![Seite MATHE - fertig eingerichtet](img/fertig.png)

*Bild:* **Fertig.** So soll es aussehen: alle Funktionen installiert, alle Prüfaufgaben OK. (Darstellung am PC nachgebildet)

**So liest du die Seite:**

- **… Funktionen sind installiert.** – so viele Funktionen stehen jetzt zur Verfügung.
- **Selbsttest: … von … OK** – beide Zahlen sollen gleich sein.
- **Jetzt speichern: ctrl + S** – der nächste Schritt.
- **Info: Variante A, Tabellen als Matrix, LibPub …/…** – so hat dein Gerät die Funktionen angenommen (Erklärung in Abschnitt 9.3). Steht hinter **LibPub** zweimal dieselbe Zahl, lassen sich die Funktionen später auch als Bibliothek verwenden (Kapitel 6).

## 3.3 Speichern

Die eingebauten Funktionen gehören jetzt zum Dokument – aber erst nach dem Speichern bleiben sie auch erhalten.

1. Drücke [ctrl] [S].

   **Du siehst:** keine Änderung auf der Seite. Laut Handbuch zeigt ein Sternchen (`*`) vor dem Dokumentnamen oben am Bildschirm ungespeicherte Änderungen an – nach dem Speichern ist es weg.

   **Sonst:** Öffnet sich ein Fenster, das nach Ordner und Namen fragt: Namen `mathe` lassen, mit [enter] bestätigen. Der zweite offizielle Weg zum Speichern ist [doc▾] [1] [4] (**Datei** > **Speichern**).

2. Drücke [enter].

   **Du siehst:** das Hauptmenü (**MATHE - Hauptmenü**). Weiter mit Kapitel 4.

> **Tipp – Beim nächsten Öffnen**
>
> Die Datei prüft kurz, ob alles da ist (**Einen Moment ...**), und zeigt dann sofort das Hauptmenü. Beginnt sie wieder mit **Willkommen!**, war die Einrichtung nicht gespeichert.

<a id="k34"></a>

## 3.4 Wenn der Bericht Fehler zeigt

Weil die Datei vor der Auslieferung nicht auf einem echten Rechner lief, ist es möglich, dass dein Gerät einzelne Funktionen anders behandelt, als die Handbücher erwarten lassen. Dann heißt die letzte Seite **MATHE - bitte lesen**. Das ist kein Schaden am Rechner. Der Bericht zeigt, welche Funktionen betroffen sind; die übrigen kannst du benutzen.

![Seite MATHE - bitte lesen mit rotem Selbsttest-Ergebnis](img/fertig_fehler.png)

*Bild:* **Beispiel:** 3 von 17 Prüfaufgaben sind fehlgeschlagen. [enter] öffnet den Bericht. (Darstellung am PC nachgebildet (Fehler absichtlich erzeugt))

![Bericht mit Fehlerliste](img/bericht_fehler.png)

*Bild:* **Der Bericht.** Oben die Zusammenfassung, darunter je Fehler der Funktionsname mit erwartetem und erhaltenem Wert. (Darstellung am PC nachgebildet (Fehler absichtlich erzeugt))

1. Speichere zuerst: [ctrl] [S]. Der Bericht wird mit dem Dokument gespeichert.

2. Drücke [enter], um den Bericht zu öffnen. (Später: Hauptmenü > **Selbsttest / Installation** > **Letzten Bericht anzeigen**.)

3. Lies den Bericht: Blättere mit [▾] bis zur letzten Zeile (**Zeichentest: …**). Was die einzelnen Zeilen bedeuten, steht in Abschnitt 9.3.

4. **Wenn du den Bericht aufheben willst:** Drücke im Bericht [ctrl] [C].

   **Du siehst:** die Meldung **Bericht kopiert**. Der ganze Text liegt jetzt in der Zwischenablage.

5. Füge eine Notizseite ein – [doc▾], dann **Einfügen** > **Notes** (in manchen deutschen Menüs **Hinweise**) – und drücke [ctrl] [V], danach [ctrl] [S].

   **Du siehst:** den Berichtstext auf der neuen Seite. Zurück zur MATHE-Seite kommst du mit [ctrl] [◂].

**Was das Ergebnis bedeutet:** Funktionen, die im Bericht mit einem Fehler stehen, haben auf deinem Gerät ein anderes Ergebnis geliefert als erwartet oder gar keines. Verwende sie nicht, oder prüfe ihre Ergebnisse besonders sorgfältig von Hand. Alle anderen geprüften Funktionen haben ihre Prüfaufgaben bestanden.

> **Wenn es anders aussieht**
>
> **Achtung: x hat einen Wert. Erst x löschen (DelVar x), dann den Selbsttest wiederholen.** – In diesem Dokument ist der Buchstabe `x` mit einer Zahl belegt, deshalb schlagen viele Prüfaufgaben fehl. Rechne einmal über das Menü eine Funktion, in deren Formular ein `x` steht (zum Beispiel `zinseszins`, so wie es vorbelegt ist); die Datei bietet dann an, `x` zu löschen (Abschnitt 4.5). Danach: Hauptmenü > **Selbsttest / Installation** > **Selbsttest starten**.
>
> **Die Installation hat nicht funktioniert.** – Tu, was am Bildschirm steht: Dokument schließen ([ctrl] [W]), Rechner neu starten, Dokument noch einmal öffnen. **Neu starten** heißt hier: ausschalten mit [ctrl] [⌂on], einschalten mit [⌂on]. Hilft das nicht: Reset wie in Abschnitt 8.4, Schritt 3, dann das Dokument noch einmal öffnen.

<a id="k4"></a>

# 4 Rechnen mit dem Menü

Das Menü führt dich in vier Schritten zum Ergebnis: Menü-Kapitel – Funktion – Eingabe – Ergebnis. Du musst keine Schreibweise auswendig kennen.

Die Menü-Kapitel der Datei sind nach Themen nummeriert, von 1 bis 30. Mit den Kapiteln dieser Anleitung haben sie nichts zu tun.

## 4.1 Fünf Regeln für jede Eingabe

- **`x` = gesuchte Größe** – In das Feld der Größe, die du ausrechnen willst, tippst du den Buchstaben `x`. Alle anderen Felder bekommen Zahlen. Die meisten Formeln lassen sich so nach jeder ihrer Größen auflösen.
- **Punkt statt Komma** – `0.06`, nicht `0,06`. Das Komma trennt am Rechner die Eingaben voneinander.
- **Prozent als Dezimalzahl** – 6 % tippst du als `0.06`. Auch `6%` ist möglich, das Prozentzeichen ist aber mühsamer zu finden (Abschnitt 5.3).
- **Listen in { }** – Mehrere Werte für ein Feld schreibst du als Liste: `{1.03,1.03,1.0325}`. Matrizen stehen in eckigen Klammern, Zeilen durch Strichpunkt getrennt: `[1,2;3,4]`.
- **Winkel in Grad** – Bei allen Geometrie-Funktionen (Dreieck, Kreissektor, Vektoren …) gibst du Winkel in Grad ein, ohne Gradzeichen. Nur bei Schwingungen, Rotation und Polarkoordinaten rechnet die Bibliothek, wie dort üblich, im Bogenmaß; das steht dann bei der Funktion.

Außerdem: Malzeichen immer schreiben (`a*b`, nicht `ab`), und die e-Funktion als `exp(x)` (Abschnitt 7.5).

<a id="k42"></a>

## 4.2 Beispiel 1: Zinseszins

**Aufgabe (a):** Ein Sparbuch über 2 000 € wird mit 6 % verzinst und läuft 6 Jahre. Welche Summe erhält man am Ende? Das Ergebnis ist 2 837,04 €.

![Hauptmenü mit markiertem Menü-Kapitel 21 Finanzmathematik](img/hauptmenue_kapitel.png)

*Bild:* **Hauptmenü.** Links die Nummer des Menü-Kapitels, rechts die Anzahl der Funktionen. (Darstellung am PC nachgebildet)

![Funktionsliste des Menü-Kapitels Finanzmathematik](img/liste.png)

*Bild:* **Funktionsliste.** Unten Schreibweise und Beschreibung der markierten Funktion. (Darstellung am PC nachgebildet)

1. Gehe im Hauptmenü mit [▾] auf das Menü-Kapitel **21 Finanzmathematik** – oder tippe seine Nummer [2] [1].

   **Du siehst:** die Zeile farbig hinterlegt.

2. Drücke [enter].

   **Du siehst:** die Liste der Funktionen dieses Menü-Kapitels.

3. Gehe mit [▾] auf **zinseszins** und drücke [enter].

   **Du siehst:** das Formular: für jede Größe eine Zeile mit Namen, Erklärung und Eingabefeld. Die Felder sind mit einem Beispiel vorbelegt – hier zufällig genau mit Aufgabe (a).

4. Prüfe die Felder: **K0** = `2000`, **i** = `0.06`, **n** = `6`, **Kn** = `x` (gesucht).

5. Drücke [enter].

   **Du siehst:** kurz **Rechne ...**, dann die Ergebnistabelle: oben die vier Größen der Formel, darunter **Kn** = 2837.038225. Gerundet sind das 2 837,04 €. Weiter unten stehen Zusatzzeilen wie **Zinsen Kn-K0** = 837.0382245.

![Formular zinseszins mit den Werten 2000, 0.06, 6 und x](img/formular.png)

*Bild:* **Formular.** Der farbig markierte Wert wird ersetzt, sobald du tippst. Unten steht der Aufruf, der gleich gerechnet wird. (Darstellung am PC nachgebildet)

![Ergebnis zinseszins: Kn = 2837.038225](img/ergebnis_zins_a.png)

*Bild:* **Ergebnis.** Oben die Größen der Formel mit dem berechneten Wert, darunter Zusatzzeilen. (Darstellung am PC nachgebildet)

**Aufgabe (c):** Aus 4 000 € sollen bei 5 % Jahreszins 5 500 € werden. Welche Laufzeit ist nötig? Das Ergebnis ist n ≈ 6,53, also 7 Jahre; dann sind es 5 628,40 €.

1. Drücke [esc], um vom Ergebnis ins Formular zurückzukehren.

2. Tippe `4000`. Der markierte alte Wert verschwindet dabei von selbst.

3. Drücke [▾] (oder [tab]) und tippe `0.05`; [▾], tippe `x`; [▾], tippe `5500`.

   **Du siehst:** unten **Aufruf: zinseszins(4000,0.05,x,5500)**.

   **Sonst:** Vertippt? [del] löscht ein Zeichen, [ctrl] [del] leert das Feld. Mit [◂] [▸] änderst du einen Wert, ohne ihn ganz zu ersetzen.

4. Drücke [enter].

   **Du siehst:** **n** = 6.527006755. Blättere mit [▾] ans Ende der Tabelle: Dort stehen unter anderem **n aufgerundet** = 7 und **Kn bei n aufger.** = 5628.401691, das Kapital nach 7 ganzen Jahren.

![Formular zinseszins mit 4000, 0.05, x, 5500](img/formular_zins_c.png)

*Bild:* **Aufgabe (c):** Das `x` steht jetzt bei der Laufzeit. (Darstellung am PC nachgebildet)

![Ergebnis: n = 6.527006755, n aufgerundet 7, Kn bei n aufger. 5628.401691](img/ergebnis_zins_c.png)

*Bild:* **Ergebnis (c), ans Ende geblättert.** Gerundet 6,53 Jahre, nach 7 ganzen Jahren 5 628,40 €. (Darstellung am PC nachgebildet)

Die Aufgaben (b) und (d) gehen genauso: (b) `zinseszins(4000,x,3,5125)` liefert i = 0.0861…, also 8,61 %; (d) `zinseszins(x,0.045,3,35000)` liefert K0 = 30670.38…, also 30 670,38 €.

<a id="k43"></a>

## 4.3 Beispiel 2: Dreieck

**Aufgabe (a):** Von einem dreieckigen Feld sind a = 70 m, b = 94 m und c = 46 m bekannt. Gesucht sind die Winkel und der Flächeninhalt. Rechne zuerst selbst – der Rechner ist deine Kontrolle.

1. Drücke [esc], bis du im Hauptmenü bist, und tippe `dreieck`.

   **Du siehst:** die Suche: Buchstaben im Hauptmenü zu tippen, filtert alle Funktionen nach Name und Beschreibung.

2. Markiere **dreieck** und drücke [enter].

   **Du siehst:** das Formular mit sechs Feldern: drei Seiten, drei Winkel. Hat ein Formular mehr Zeilen, als auf die Seite passen, blätterst du mit [▾] weiter.

3. Trage ein: **a** = `70`, **b** = `94`, **c** = `46`, die drei Winkel jeweils `x`. (Auch dieses Formular ist schon so vorbelegt.)

4. Drücke [enter] und blättere im Ergebnis mit [▾].

   **Du siehst:** α = 45.59°, β = 106.42°, γ = 28.00°, Fläche A = 1544.37 (m²), dazu Umfang, Umkreis- und Inkreisradius und die drei Höhen.

![Formular dreieck mit a=70, b=94, c=46 und x für die Winkel](img/formular_dreieck.png)

*Bild:* **Formular.** Drei Größen bekannt, die anderen `x`. (Darstellung am PC nachgebildet)

![Ergebnis dreieck, oberer Teil](img/ergebnis_dreieck.png)

*Bild:* **Ergebnis, oben.** Rechts ein Strich: Es gibt keine zweite Lösung. (Darstellung am PC nachgebildet)

![Ergebnis dreieck, unterer Teil](img/ergebnis_dreieck_unten.png)

*Bild:* **Ergebnis, weitergeblättert.** (Darstellung am PC nachgebildet)

**Aufgabe (b):** a = 133 m, b = 109 m, α = 47,4°. Trage `133`, `109`, `x`, `47.4`, `x`, `x` ein. Ergebnis: c = 179.85, β = 37.10°, γ = 95.50°, Fläche 7215.18 m².

Bei zwei Seiten und einem Winkel, der einer davon gegenüberliegt, kann es zwei Dreiecke geben; dann füllt die Funktion die dritte Spalte mit der zweiten Lösung. Hier gibt es nur eine.

<a id="k44"></a>

## 4.4 Beispiel 3: Stammfunktion durch Ableiten prüfen

**Aufgabe:** Gesucht ist eine Stammfunktion von f(x) = 2 sin(3x) + e⁻ˣ, samt Probe. Deine Rechnung ergibt F(x) = −⅔ cos(3x) − e⁻ˣ. Die Probe: F ableiten – es muss f herauskommen.

1. Tippe im Hauptmenü `ableitung`, markiere die Funktion **ableitung** und drücke [enter].

2. Tippe in das Feld **f** deinen Term: `-2/3*cos(3*x)-exp(-x)`. Das Feld **x** (die Variable) bleibt `x`.

   **Sonst:** Das Minus vor einer Zahl tippst du mit [(−)], das Rechenminus mit [−]. `cos(` und `exp(` kannst du mit den Buchstabentasten schreiben.

3. Drücke [enter].

   **Du siehst:** das Ergebnis **2\*sin(3\*x)+e^(−x)** – genau f(x). Deine Stammfunktion stimmt.

![Formular ableitung mit dem Term -2/3*cos(3*x)-exp(-x)](img/formular_ableitung.png)

*Bild:* **Formular.** Ein Term als Eingabe; lange Eingaben rollen im Feld mit. (Darstellung am PC nachgebildet)

![Ergebnis ableitung: 2*sin(3*x)+e^(−x)](img/ergebnis_ableitung.png)

*Bild:* **Ergebnis.** Ein Term statt einer Tabelle. (Darstellung am PC nachgebildet)

> **Tipp: Ergebnis prüfen lassen**
>
> Im Hauptmenü unter **30 Ergebnis prüfen** stehen Funktionen, die dein Ergebnis direkt mit **RICHTIG** oder **FALSCH** beantworten – zum Beispiel, ob zwei Terme gleichwertig sind (`gleich`) oder ob dein Term die Ableitung ist (`istableitung`). Für dieses Beispiel passt `iststammfkt`: Ihr Formular ist schon mit f und deiner Stammfunktion F vorbelegt. Die Beschreibung jeder Funktion zeigt [ctrl] [trig] (Abschnitt 4.6).

## 4.5 Was dir das Menü sonst noch sagt

![Formular mit rotem Hinweis: Punkt statt Komma verwenden](img/komma.png)

*Bild:* **Komma getippt.** Die Datei rechnet nicht, sondern zeigt, welches Feld gemeint ist. (Darstellung am PC nachgebildet)

![Ergebnisseite mit rotem Text Fehler: genau eine Größe muss x sein](img/fehlertext.png)

*Bild:* **Zwei Felder mit x.** Die Funktion antwortet mit einem roten Satz, der mit **Fehler:** beginnt. (Darstellung am PC nachgebildet)

![Seite x hat einen Wert](img/x_wert.png)

*Bild:* **x ist belegt.** [enter] löscht den Wert von x und rechnet weiter. (Darstellung am PC nachgebildet)

**x hat einen Wert**: Irgendwann wurde in diesem Dokument dem Buchstaben `x` eine Zahl zugewiesen. Dann kann der Rechner nicht mehr „nach x“ rechnen. [enter] löscht den Wert (das ist der Befehl `DelVar x`) und rechnet sofort weiter; [esc] bricht ab.

- **Roter Hinweis im Formular** (**Feld i: Punkt statt Komma verwenden (0.5)**, **Feld … ist leer**, **Liste in { } schreiben**): Eingabe ausbessern, noch einmal [enter].
- **Roter Satz als Ergebnis** (**Fehler: …**): Die Funktion hat gerechnet, aber die Eingabe ergibt keinen Sinn – zu viele oder zu wenige `x`, ein unmögliches Dreieck, eine Division durch null. Der Satz sagt, was nicht passt. [esc] führt zurück ins Formular.
- **Fehler 930: … und ähnliche Zeilen mit Nummer**: eine Fehlermeldung des Rechners selbst, von der Datei ins Deutsche übersetzt (Kapitel 8).

## 4.6 Tasten im Menü

| Taste | Wirkung |
|---|---|
| [▴] [▾] | Zeile wählen, im Formular das Feld wechseln, in langen Seiten blättern |
| [enter] | öffnen oder rechnen |
| [esc] | eine Ebene zurück |
| [tab] | nächstes Feld |
| [del] · [ctrl] [del] | ein Zeichen löschen · das ganze Feld leeren |
| [◂] [▸] | im Feld die Schreibmarke bewegen (ein markierter Wert bleibt dann stehen); bei breiten Tabellen weitere Spalten zeigen |
| Buchstaben | im Hauptmenü und in Listen: Suche nach Name oder Beschreibung, zum Beispiel `zins` |
| Ziffern | im Hauptmenü: zum Menü-Kapitel mit dieser Nummer springen |
| [ctrl] [trig] | in Liste oder Formular: ganze Beschreibung der Funktion mit allen Eingaben und einem Beispiel |
| [menu] | Menü der Seite: Hauptmenü, Suche, Hilfe, Beschreibung der Funktion; Selbsttest, Neu installieren, Bericht |
| [ctrl] [C] | im Formular und im Ergebnis: den Aufruf kopieren, zum Beispiel `zinseszins(2000,0.06,6,x)` – zum Einfügen im Calculator (Kapitel 5) |
| [tab] im Ergebnis | bei Zahlentabellen zwischen exakter und dezimaler Anzeige umschalten |

![Suche nach zins](img/suche.png)

*Bild:* **Suche.** Im Hauptmenü einfach lostippen. (Darstellung am PC nachgebildet)

![Beschreibung der Funktion zinseszins](img/beschreibung.png)

*Bild:* **Beschreibung** mit [ctrl] [trig]. (Darstellung am PC nachgebildet)

![Ergebnis kreis mit exakten Werten und Dezimalwerten](img/ergebnis_exakt.png)

*Bild:* **Exakt und dezimal.** Rechts hinter **~** der Näherungswert. (Darstellung am PC nachgebildet)

Liefert eine Funktion exakte Werte wie `25*π`, zeigt das Menü rechts daneben hinter **~** den Dezimalwert. [tab] schaltet bei Zahlentabellen zwischen exakter und dezimaler Anzeige um.

Eine Kurzfassung dieser Seite steckt auch im Rechner: Hauptmenü > **Hilfe**.

> **Tipp – Fertig für heute**
>
> - [⌂on] führt zum Startbildschirm; das Dokument bleibt offen. Zurück kommst du über den Eintrag **Aktuell**.
> - [ctrl] [W] schließt das Dokument. Fragt der Rechner, ob gespeichert werden soll, ist **Ja** immer richtig. **Nein** verwirft nur, was du seit dem letzten Speichern geändert hast – ist die Einrichtung (Kapitel 3) einmal gespeichert, geht dabei nichts Wichtiges verloren.
> - [ctrl] [⌂on] schaltet den Rechner aus; laut Handbuch bleiben Einstellungen und Speicherinhalte erhalten. Nach drei Minuten ohne Tastendruck schaltet er sich auch von selbst aus.

<a id="k5"></a>

# 5 Direkt im Calculator rechnen

Wer die Schreibweise einer Funktion kennt, ist ohne Menü schneller: Aufruf eintippen, [enter]. Das geht auf einer Calculator-Seite im selben Dokument.

## 5.1 Eine Calculator-Seite einfügen

1. Öffne **mathe** (falls nicht schon offen) und warte auf das Hauptmenü.

2. Drücke [doc▾] und wähle **Einfügen** > **Calculator** (in den Menübildern der Handbücher beider Generationen sind das die Tasten [doc▾] [4] [3]).

   **Du siehst:** eine neue, leere Seite mit einer Eingabezeile. Oben am Bildschirm gibt es jetzt zwei Seiten (1.1 und 1.2).

   **Sonst:** Zweiter offizieller Weg: [ctrl] [I] fügt eine leere Seite ein und fragt nach der Anwendung – wähle **Calculator**. Nimm im Menü **Einfügen** **nicht** den Punkt **Problem**. Ein „Problem“ ist ein Teil eines Dokuments mit eigenen Variablen; die Seitennummer oben (1.1, 1.2 …) beginnt mit der Nummer des Problems. In einem neuen Problem (Seiten 2.1, 2.2 …) sind die Funktionen nicht bekannt.

3. Speichere mit [ctrl] [S]. Die Seite bleibt dann im Dokument.

Zwischen den Seiten wechselst du mit [ctrl] [◂] und [ctrl] [▸]: links das Menü, rechts der Calculator.

## 5.2 Rechnen

1. Tippe auf der Calculator-Seite den Aufruf, zum Beispiel:

   ```
   zinseszins(2000,0.06,6,x)
   ```

2. Drücke [enter].

   **Du siehst:** rechts das Ergebnis als kleine Tabelle (eine Matrix mit zwei Spalten: Bezeichnung und Wert).

   **Sonst:** Gibt der Rechner nur deinen Aufruf unverändert zurück, kennt er die Funktion hier nicht: Tippfehler im Namen, falsches Dokument, ein zweites „Problem“ oder das Scratchpad – den Schnellrechner hinter der Taste mit dem Rechner-Symbol, der außerhalb jedes Dokuments rechnet (Abschnitt 8.3).

3. Für Dezimalzahlen statt Brüchen und Wurzeln: [ctrl] [enter] statt [enter].

| Eingabe | Liefert |
|---|---|
| `hilfe()` | die Bedienhinweise und die Liste der Menü-Kapitel mit ihren Nummern |
| `kapitel(21)` | alle Funktionen des Menü-Kapitels 21 mit Schreibweise und Kurzbeschreibung |
| `suche("zins")` | alle Funktionen, deren Name oder Beschreibung das Wort enthält. Suchwort in Anführungszeichen und in Kleinbuchstaben. |
| `ueber()` | die Version der Bibliothek |

> **Tipp: Aufruf aus dem Menü holen**
>
> Fülle das Formular im Menü aus und drücke [ctrl] [C] (**Aufruf kopiert**). Wechsle mit [ctrl] [▸] zum Calculator und füge ihn mit [ctrl] [V] ein. So lernst du die Schreibweisen nebenbei.
>
> Eine frühere Eingabe holst du im Calculator zurück, indem du sie mit [▴] markierst und [enter] drückst.

<a id="k53"></a>

## 5.3 Sonderzeichen eintippen

Die Tastenfolgen stammen aus den Handbüchern und gelten für beide Generationen.

| Zeichen | Tasten | Wofür |
|---|---|---|
| `{ }` | [ctrl] [)] | Listen: `{1,2,3}` |
| `[ ]` | [ctrl] [(] | Matrizen und Vektoren: `[1,2;3,4]` |
| `;` `:` `'` `!` `?` | [?!▸] – mehrmals drücken oder mit den Pfeilen wählen, dann [enter] | Strichpunkt trennt die Zeilen einer Matrix |
| `"` | [ctrl] [×] – oder über [?!▸] | Text: `suche("zins")` |
| `\` | [⇧shift] [÷] – oder über [?!▸] | Bibliotheksaufruf: `mathe\kreis(5,x,x)` |
| `_` | [ctrl] [␣] (Leertaste) | selten nötig |
| `−` als Vorzeichen | [(−)] | negative Zahl: `quadgl(1,−1,−1)`. Laut Handbuch: „Zum Eingeben einer negativen Zahl drücken Sie [(−)]“. |
| `−` als Rechenzeichen | [−] | Subtraktion: `5−3` |
| `%` | 2. Generation: über [?!▸]; sonst Symbolpalette [ctrl] [Katalog] | `6%` statt `0.06` |
| `π` | [π▸] – oder die Buchstaben `pi` | `gradzurad(180)` liefert π |
| `≠ ≤ ≥ < >` | [ctrl] [=] | Vergleiche |
| jedes andere Zeichen | [ctrl] [Katalog] öffnet die Symbolpalette; mit den Pfeilen wählen, [enter] |  |

[Katalog] ist die Taste mit dem aufgeschlagenen Buch. Im Menü der Datei (Kapitel 4) gelten dieselben Tasten, soweit der Rechner sie an die Datei weitergibt – das ist nicht geprüft. Klappt dort ein Zeichen nicht, rechne diese Aufgabe im Calculator.

## 5.4 Ergebnisse lesen

- **Tabellen.** Viele Funktionen antworten mit einer Matrix aus zwei Spalten: links die Bezeichnung, rechts der Wert. Im Menü der Datei wird daraus eine lesbare Tabelle.
- **Stellenzahl.** Der Calculator zeigt so viele Ziffern, wie in den Dokumenteinstellungen unter **Angezeigte Ziffern** steht – in dieser Datei voraussichtlich **Fließ6**, also sechs Ziffern (2837.04). Das Menü der Datei zeigt bis zu zehn. Mehr Stellen im Calculator: Abschnitt 7.4. Der Winkelmodus der Datei ist voraussichtlich Bogenmaß (Abschnitt 7.2).
- **Lange Ergebnisse.** Laut Referenzhandbuch markierst du das Ergebnis mit [▴] und fährst dann mit [◂] [▸] durch das ganze Ergebnis. Im Menü der Datei blätterst du einfach mit [▾].
- **Texte.** **"Fehler: …"** ist eine Antwort der Funktion auf eine unpassende Eingabe, **"RICHTIG: …"** und **"FALSCH: …"** sind die Antworten der Prüf-Funktionen.

Schreibweise und Bedeutung der Eingaben jeder Funktion zeigt das Menü der Datei mit [ctrl] [trig] (Abschnitt 4.6).

<a id="k6"></a>

# 6 In allen Dokumenten verwenden (Bibliothek)

Bisher funktionieren die Funktionen nur in der Datei `mathe` selbst. Liegt die Datei im Ordner `MyLib`, behandelt der Rechner sie als „Bibliothek“: Dann kannst du die Funktionen aus jedem Dokument aufrufen.

> **Achtung – Voraussetzungen**
>
> - Die Einrichtung ist durchgelaufen **und gespeichert** (Kapitel 3).
> - Auf der Seite **fertig eingerichtet** beziehungsweise im Bericht steht hinter **LibPub** zweimal dieselbe Zahl. Steht dort **ohne LibPub** oder **kein LibPub**, hat dein Gerät die Funktionen nicht als Bibliothek angenommen: Dann geht dieses Kapitel nicht – Kapitel 4 und 5 funktionieren trotzdem.
> - Ob das Programm in `mathe` die Funktionen als Bibliothek anlegen kann, ist nur für Betriebssystem 3.2 durch Dateien anderer Autoren belegt, für 4.5 bis 6.x nicht. Dein Bericht zeigt, wie es bei dir ist.

## 6.1 Die Datei nach MyLib bringen

Liegt `mathe` schon in `MyLib` (weil du sie gleich dorthin übertragen hast), überspringe diesen Abschnitt.

### Weg 1: im Dateibrowser kopieren

1. Schließe das Dokument: [ctrl] [W]. Fragt der Rechner nach dem Speichern, antworte **Ja**.

2. Drücke [⌂on] [2] (Dateibrowser: **Eigene Dateien** beziehungsweise **Durchsuchen**) und markiere **mathe**.

3. Drücke [ctrl] [C] (kopieren).

4. Markiere den Ordner `MyLib` und drücke [ctrl] [V] (einfügen).

   **Du siehst:** im Ordner `MyLib` eine Datei **mathe** (Ordner mit [enter] öffnen).

   **Sonst:** Gibt es keinen Ordner `MyLib`: [menu] [1] legt im Dateibrowser einen neuen Ordner an; nenne ihn genau `MyLib`. Ein Versehen machst du mit [ctrl] [Z] rückgängig.

5. Lösche die alte Datei außerhalb von `MyLib`, damit es nur eine gibt: markieren, [del], mit **Ja** bestätigen.

### Weg 2: „Speichern unter“

1. Drücke im geöffneten Dokument [doc▾] [1] [5] (**Datei** > **Speichern unter**).
2. Drücke [⇧shift] [tab], um in die Ordnerliste zu kommen, gehe mit [▾] auf `MyLib` und drücke [Klick].
3. Lass den Namen `mathe` stehen und bestätige mit **Speichern**.
4. Die alte Datei liegt noch an ihrem alten Platz. Schließe das Dokument ([ctrl] [W]), öffne den Dateibrowser ([⌂on] [2]) und lösche die alte **mathe** außerhalb von `MyLib`: markieren, [del], **Ja**. Behalte nur die in `MyLib`.

## 6.2 Bibliotheken aktualisieren

Der Rechner bemerkt eine neue oder geänderte Bibliothek erst, wenn du ihn dazu aufforderst. Die Handbücher nennen dafür zwei Wege; probiere den ersten, dann den zweiten.

| Weg | Tasten | Quelle |
|---|---|---|
| **1** | in einem beliebigen geöffneten Dokument [doc▾], dann [6] **Bibliotheken aktualisieren** | Handbuch (Bildschirmfotos des Menüs, beide Generationen) |
| **2** | [ctrl] [menu], dann **Bibliotheken aktualisieren** wählen | Handbuch („Handheld: Drücken Sie ctrl menu und wählen Sie Bibliotheken aktualisieren“) |
| **3** | auf einer Calculator-Seite [menu], dann **Aktionen** > **Bibliothek** > **Bibliotheken aktualisieren** | Unterrichtsmaterial (französische Menüs, altes Betriebssystem) – deutsche Bezeichnungen nicht belegt |

Eine Rückmeldung nach dem Aktualisieren beschreibt das Handbuch nicht. Ob es geklappt hat, zeigt der nächste Abschnitt. Du musst es wiederholen, wenn du die Datei neu aufspielst oder **Neu installieren** benutzt hast.

> **Tipp aus einem Forum**
>
> Ist die Bibliotheksdatei selbst noch geöffnet, schließe sie ([ctrl] [W]) und aktualisiere noch einmal.

## 6.3 Aufrufen: mathe\name(…)

1. Öffne ein beliebiges anderes Dokument mit einer Calculator-Seite – oder lege ein neues an: [⌂on] [1], dann **Calculator**.

2. Tippe den Namen der Datei, einen umgekehrten Schrägstrich und den Aufruf:

   ```
   mathe\zinseszins(2000,0.06,6,x)
   ```

   **Du siehst:** dasselbe Ergebnis wie in Kapitel 5.

   **Sonst:** Die Meldung **Bibliotheks-Dokument nicht gefunden** heißt laut Referenzhandbuch: Die Datei liegt nicht in `MyLib`, oder die Bibliotheken wurden nicht aktualisiert.

Den umgekehrten Schrägstrich `\` tippst du mit [⇧shift] [÷].

## 6.4 Aus dem Katalog einfügen

1. Drücke auf einer Calculator-Seite [Katalog] (die Taste mit dem Buch) und dann [6].

   **Du siehst:** die Registerkarte der Bibliotheken, darin `mathe` (und die mitgelieferte Bibliothek `linalgCAS`).

2. Gehe mit [▾] auf `mathe`, öffne den Eintrag und gehe auf die gewünschte Funktion.

   **Du siehst:** unten am Bildschirm eine Hilfezeile mit der Schreibweise, zum Beispiel **zinseszins(K0,i,n,Kn): …**. [tab] und dann [enter] vergrößert die Hilfe.

   **Sonst:** Wie man den Eintrag einer Bibliothek aufklappt, beschreibt das Handbuch nicht eigens – versuche [enter] oder [▸]. Fehlt `mathe` in der Liste: Abschnitt 6.2 wiederholen.

3. Drücke [enter].

   **Du siehst:** den Namen in der Eingabezeile – laut Unterrichtsmaterial mit vorangestelltem `mathe\`; das Handbuch sagt nur: Objekt einfügen, Werte ergänzen. Ergänze die Werte in der Klammer und drücke [enter].

## 6.5 Kürzer tippen mit libShortcut

Mit einem einmaligen Befehl je Dokument legst du eine Abkürzung an:

```
libShortcut("mathe","m")
```

Danach genügt `m.zinseszins(2000,0.06,6,x)` – mit Punkt statt Schrägstrich. Die Funktionen erscheinen dann auch in der Liste der Taste [var]. Nach Unterrichtsmaterial gilt die Abkürzung nur in dem „Problem“ des Dokuments, in dem du sie angelegt hast, und bleibt beim Speichern erhalten. `libShortcut` findest du auch im Katalog ([Katalog] [1], alle Befehle alphabetisch).

## 6.6 Grenzen

- **Kein Menü.** In anderen Dokumenten gibt es nur die Funktionen; das Menü mit den Formularen gibt es nur in der Datei `mathe` selbst.
- **Prüfungsmodus.** In diesem Modus sperrt der Rechner alle vorhandenen Dokumente und den Zugriff auf Bibliotheken (Abschnitt 7.7).
- **Scratchpad.** Das Scratchpad (die Taste mit dem Rechner-Symbol) hat eigene Variablen. Ob dort `mathe\…` funktioniert, ist nicht dokumentiert – nimm eine Calculator-Seite in einem Dokument.

<a id="k7"></a>

# 7 Wichtige Regeln und typische Stolpersteine

## 7.1 x darf keinen Wert haben

Die ganze Bibliothek beruht darauf, dass `x` „frei“ ist – ein Buchstabe ohne Zahl dahinter. Hast du in einem Dokument einmal `x:=5` gerechnet oder etwas in `x` gespeichert, setzt der Rechner überall 5 ein, und die Funktionen melden zum Beispiel **Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)**.

- **Im Menü** erkennt die Datei das selbst und bietet an, x zu löschen (Abschnitt 4.5).
- **Im Calculator** gibst du `DelVar x` ein und drückst [enter]. Den Befehl holst du am sichersten aus dem Katalog ([Katalog] [1], alle Befehle alphabetisch, dort **DelVar**) und tippst dahinter `x`.
- **In anderen Dokumenten** (Bibliothek, Kapitel 6) zählt das `x` des Dokuments, in dem du gerade rechnest.

Dasselbe gilt für jeden anderen Buchstaben, den du als Variable übergibst – etwa `t` in `ableitung(t^2,t)`.

## 7.2 Winkelmodus und Dezimalrechnung stellt jede Funktion selbst ein

Jede Funktion stellt für die Dauer ihrer Rechnung selbst ein, was sie braucht – Grad oder Bogenmaß und, wo sie Dezimalzahlen liefert, das Rechnen mit Dezimalzahlen – und ändert die Einstellungen deines Dokuments nicht. Zwei Dokumenteinstellungen wirken trotzdem auf die Funktionen:

- **CAS-Modus** muss **Ein** sein (Abschnitt 7.3).
- **Berechnungsmodus**: Steht er auf **Approximiert**, kommen auch die sonst exakten Ergebnisse (`25*π`, `√(5)`) als Dezimalzahl – laut Handbuch werden dann alle Ergebnisse des Dokuments genähert. Für exakte Ergebnisse **Auto** oder **Exakt** wählen (Weg wie in 7.3, Zeile **Berechnungsmodus**).

Auf alles, was du **selbst** in den Calculator tippst, wirken die Einstellungen ohnehin, ebenso **Angezeigte Ziffern** auf die Anzeige jedes Ergebnisses (7.4). Die Datei `mathe` steht voraussichtlich auf **Bogenmaß** – so legt das Bauwerkzeug, mit dem sie erzeugt wurde, jede Datei an; am Gerät nicht geprüft. Auf ihrer Calculator-Seite ist `sin(30)` dann nicht 0,5. Wer dort selbst mit Grad rechnet, stellt das Dokument um: Weg wie in 7.3, Zeile **Winkel**, **Grad**. Der Winkelmodus steht oben am Bildschirm (laut Handbuch als Kürzel für Grad, Bogenmaß oder Neugrad).

## 7.3 Der CAS-Modus muss eingeschaltet sein

In den Dokumenteinstellungen beider Generationen gibt es die Zeile **CAS-Modus** mit den Werten **Ein**, **Exakt arithmetisch** und **Aus**. Laut Handbuch unterstützt nur **Ein** „CAS-Funktionen und Symbolmanipulation“ – also das Rechnen mit Buchstaben wie `x`, auf dem diese Bibliothek beruht. Liefern auffallend viele Funktionen Fehler, sieh dort nach: [⌂on] [5] [2] (**Einstellungen** > **Dokumenteinstellungen**), mit [tab] zur Zeile, mit [▸] die Auswahl öffnen, **Ein** wählen, mit **OK** bestätigen. Wie sich die Bibliothek bei **Aus** verhält, ist nicht getestet.

## 7.4 Exakt oder dezimal, und wie viele Stellen

- **Exakt:** Funktionen aus Algebra, Geometrie mit π, Folgen, Vektoren und Analysis antworten exakt (`25*π`, `1/2`, `√(5)`). Das Menü zeigt den Dezimalwert daneben; im Calculator bekommst du ihn mit [ctrl] [enter]. Steht der Berechnungsmodus des Dokuments auf **Approximiert**, kommen auch diese Ergebnisse als Dezimalzahl (Abschnitt 7.2).
- **Dezimal:** Dreiecksberechnung, Statistik, Wahrscheinlichkeit, Finanzmathematik und Wachstum antworten immer mit Dezimalzahlen.
- **Nicht gerundet:** Die Funktionen runden nicht. Lehrbücher runden meist auf zwei Stellen; vergleiche also 2837.038225 mit 2 837,04. Hast du mit gerundeten Zwischenergebnissen weitergerechnet, darf dein Ergebnis in den letzten Stellen abweichen.
- **Mehr Stellen im Calculator:** [⌂on] [5] [2], in der Zeile **Angezeigte Ziffern** eine größere Einstellung wählen (zum Beispiel **Fließ10**), mit **OK** bestätigen. Achtung: Laut Handbuch gilt das dann auch als Vorgabe für neue Dokumente und das Scratchpad. Ein einzelnes Ergebnis zeigt der Rechner laut Handbuch in voller Genauigkeit, wenn du es im Verlauf mit [▴] markierst.

## 7.5 Schreibweisen, die der Rechner anders versteht

| Du meinst | Tippe | Nicht | Warum |
|---|---|---|---|
| a mal b | `a*b` | `ab` | Ohne Malzeichen ist `ab` für den Rechner ein einziger Name. |
| x mal (x+1) | `x*(x+1)` | `x(x+1)` | Ein Name mit Klammer dahinter ist ein Funktionsaufruf. Meldung des Rechners: **Implizierte Multiplikation ungültig**. |
| e hoch x | `exp(x)` oder Taste [eˣ] | Buchstabe `e`, dann `^` | Der Buchstabe e ist eine gewöhnliche Variable. Laut Handbuch: Die Taste [eˣ] „ist nicht das gleiche wie das Drücken von E auf der Tastatur“. |
| 0,06 | `0.06` | `0,06` | Das Komma trennt Eingaben. |
| −5 | [(−)] `5` | [−] `5` | Die Taste [−] ist das Rechenzeichen. |
| Wurzel aus 2 | `sqrt(2)` oder [ctrl] [x²] |  | Beides ergibt √. |

Groß- und Kleinschreibung ist bei Namen egal: `Zinseszins` und `zinseszins` sind dasselbe.

## 7.6 Lehrbuch-Definitionen und eingebaute Befehle

Manche Größen sind in Lehrbüchern anders festgelegt als in den eingebauten Befehlen des Rechners. Die Bibliothek folgt der üblichen Schul- und Lehrbuch-Form; wo es Unterschiede gibt, sagt es die Beschreibung der Funktion.

**Quartile**

Die übliche Schuldefinition legt Quartile nur in Worten fest: „Mindestens 25 % der Werte sind kleiner oder gleich q₁, zugleich sind mindestens 75 % der Werte größer oder gleich q₁.“ Viele Taschenrechner bestimmen q₁ und q₃ stattdessen als Median der unteren und oberen Hälfte der Liste. Die beiden Verfahren liefern nicht immer dasselbe: Für die Liste 4, 7, 8, 9, 12, 15, 16, 23, 42 gibt die Schuldefinition q₁ = 8 und q₃ = 16, die Hälften-Methode 7,5 und 19,5. Die Bibliothek rechnet nach der Schuldefinition; die Funktion `quartile` zeigt zum Vergleich beide Paare. Nach welcher Methode die eingebaute Statistik des Rechners rechnet, steht nicht im Referenzhandbuch.

**Standardabweichung**

Das s vieler Lehrbücher teilt durch n, sₙ₋₁ durch n−1. In der eingebauten Statistik des Rechners heißt die Größe mit Teiler n dagegen `σx` und die mit n−1 `sx`. Die Bibliothek beschriftet ihre Ergebnisse wie die Lehrbücher und nennt die eingebauten Namen in der Beschreibung.

**Unterjährige Zinsen**

Die Lehrbuch-Form rechnet mit dem **konformen** (äquivalenten) Zinssatz iₘ = (1+i)^(1/m) − 1, Banken oft mit dem nominellen i/m. Bei 4 % und 12 Perioden sind das 0,327 % gegen 0,333 % im Monat. Die Bibliothek folgt der Lehrbuch-Form; für die Bankrechnung gibt es die eigene Funktion `nominalzins`. Lässt eine Aufgabe beide Lesarten zu, rechne beide.

**Winkel**

Bogen- und Sektorformeln verwenden üblicherweise Grad, die allgemeine Sinusfunktion und Schwingungen Bogenmaß. Die Funktionen stellen das jeweils selbst ein; du musst nur wissen, was du eingibst (steht im Formular bei jedem Feld).

## 7.7 Prüfungsmodus

Der Prüfungsmodus sperrt laut Handbuch vorübergehend alle vorhandenen Dokumente und den Zugriff auf Bibliotheken; im Dateibrowser ist nur noch ein eigener Prüfungsordner zu sehen. Nach dem Verlassen des Modus ist alles wieder da. **`mathe` ist ein Werkzeug zum Üben und Nachprüfen zu Hause** – in einer Prüfung im Prüfungsmodus steht es nicht zur Verfügung, und ob es in einer Prüfung ohne diesen Modus erlaubt wäre, musst du vorher klären.

## 7.8 Kleinigkeiten, die Zeit kosten

- **Speichern nicht vergessen.** Fragt der Rechner beim Schließen, ob gespeichert werden soll, ist **Ja** immer richtig. **Nein** verwirft alles seit dem letzten Speichern – vor dem ersten Speichern also auch die Einrichtung (Kasten „Fertig für heute“ in 4.6).
- **Nur im ersten „Problem“.** Ein Dokument kann mehrere Probleme enthalten; die Funktionen gibt es in der Datei `mathe` nur im ersten.
- **Sicherungskopie.** Heb die Datei `mathe.tns` am PC auf. Laut Handbuch löscht ein Betriebssystem-Update keine Dokumente – eine Kopie schadet trotzdem nicht.
- **Listen ohne Klammern.** `1,2,3` in einem Listenfeld sind für den Rechner drei Eingaben; die Datei weist dich darauf hin.

<a id="k8"></a>

# 8 Wenn etwas nicht klappt

## 8.1 Übertragung und Start

| Was du siehst | Wahrscheinliche Ursache | Was du tust |
|---|---|---|
| `lsusb` zeigt keine Zeile mit `0451` | Kabel ohne Datenleitungen, USB-Verteiler, Rechner aus | Rechner einschalten, Originalkabel, direkt am PC, anderen Anschluss probieren |
| Chrome zeigt keinen Rechner oder „Zugriff verweigert“ | udev-Regel fehlt oder Rechner seither nicht neu angesteckt; ein anderes Programm hält den Rechner | Abschnitt 2.2 wiederholen, ab- und anstecken, andere Tabs und Programme schließen |
| Die Übertragungsseite hängt | bekannte Schwäche der Beta-Version | Kabel ab, Seite neu laden, neu verbinden; sonst Route C |
| Am Rechner ist keine Datei **mathe** | anderer Ordner, oder Übertragung abgebrochen | [⌂on] [2], [menu] [7] klappt alle Ordner auf; sonst neu übertragen |
| Die Datei heißt `mathe(2)` | es gab schon eine Datei `mathe` | beide löschen (markieren, [del], **Ja** – Abschnitt 8.5), neu übertragen – als Bibliothek funktioniert nur der Name `mathe` |
| Beim Öffnen: Meldung, das Dokument habe ein falsches Format oder brauche neuere Software | Datei beim Übertragen beschädigt – oder dein Betriebssystem lehnt Dateien aus dem verwendeten Konverter ab (ein solcher Fall ist bekannt, aber ungeklärt) | neu übertragen, möglichst auf anderem Weg (Kapitel 2); hilft das nicht, ist die Datei auf diesem Betriebssystem nicht nutzbar |
| Die Seite bleibt leer | Programmfehler der Datei gleich beim Start | schließen ohne Speichern ([ctrl] [W], **Nein**), neu öffnen; bleibt es so: Datei neu übertragen (Abschnitt 8.5) |
| **Einen Moment ...** bleibt stehen | der Zeitgeber der Datei läuft auf deinem Gerät nicht an | [enter] drücken, bei Bedarf mehrmals |
| **Bitte enter immer wieder drücken, bis der Balken voll ist.** | wie oben; die Datei arbeitet dann bei jedem Tastendruck weiter | genau das tun – es dauert, aber es funktioniert |
| **MATHE - Programmfehler** mit einer Meldung | Fehler im Programm der Datei | Meldung lesen, [esc] führt ins Hauptmenü; kommt der Fehler immer an derselben Stelle, diesen Weg meiden (zum Beispiel im Calculator rechnen, Kapitel 5) |

## 8.2 Einrichtung und Selbsttest

| Was du siehst | Wahrscheinliche Ursache | Was du tust |
|---|---|---|
| **Selbsttest: 14 von 17 OK** in Rot | einzelne Funktionen rechnen auf deinem Gerät anders als am PC | speichern, Bericht lesen (Abschnitt 3.4); die übrigen Funktionen sind benutzbar |
| **Nur … von … Funktionen installiert!** | dein Gerät hat einzelne Definitionen abgelehnt | wie oben; im Bericht stehen die Namen unter **Fehler bei der Installation** |
| **Die Installation hat nicht funktioniert.** | das Gerät nimmt gar keine Definition an | Dokument schließen, Rechner neu starten (aus: [ctrl] [⌂on], ein: [⌂on]; sonst Reset wie in 8.4), noch einmal öffnen |
| **Hinweis: Auf diesem Gerät sind die Funktionen nur in diesem Dokument nutzbar (kein LibPub).** | das Gerät hat die Funktionen angenommen, aber nicht als Bibliothek | Menü und Calculator in der Datei funktionieren; Kapitel 6 nicht |
| **Installation abgebrochen (… von …)** | du hast [esc] gedrückt | [enter] = jetzt fertig installieren |
| Beim Öffnen beginnt wieder **Willkommen!** | nach der Einrichtung nicht gespeichert | durchlaufen lassen, dann [ctrl] [S] |
| Im Menü: **Die Funktion … ist nicht installiert.** | diese Funktion wurde bei der Einrichtung abgelehnt oder gelöscht | Hauptmenü > **Selbsttest / Installation** > **Neu installieren** |

## 8.3 Beim Rechnen

| Was du siehst | Wahrscheinliche Ursache | Was du tust |
|---|---|---|
| Ergebnis ist ein Satz, der mit **Fehler:** beginnt | die Eingabe passt nicht zur Formel | Satz lesen – er nennt den Grund; Eingabe ausbessern |
| **Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)** | kein Feld oder mehrere Felder mit `x` – oder `x` hat einen Wert | genau ein `x` setzen; sonst `DelVar x` (Abschnitt 7.1) |
| Der Calculator gibt den Aufruf unverändert zurück | die Funktion ist hier nicht bekannt: Tippfehler, anderes Dokument, zweites Problem, Scratchpad | Namen prüfen; in der Datei `mathe` rechnen oder `mathe\` voranstellen (Kapitel 6) |
| **Zu wenig Argumente** / **Zu viele Argumente** (im Menü der Datei: **Fehler 930: Zu wenige Argumente** / **Fehler 940: Zu viele Argumente**) | Anzahl der Werte in der Klammer stimmt nicht – oft ein Dezimalkomma | Werte zählen, Punkt statt Komma |
| **Argument muss Variablenname sein.** | die Variable (meist `x`) hat einen Wert | `DelVar x` |
| **Test ergab nicht WAHR oder FALSCH.** | ein Buchstabe steht, wo eine Zahl verlangt ist | nur an den vorgesehenen Stellen `x` verwenden, sonst Zahlen |
| **Bibliotheks-Dokument nicht gefunden** | Datei nicht in `MyLib` oder Bibliotheken nicht aktualisiert | Abschnitte 6.1 und 6.2 |
| **Bibliotheksvariable nicht gefunden** | Funktionsname falsch geschrieben, oder die Funktion ist nicht als Bibliothek sichtbar | Namen prüfen ([Katalog] [6]); Bibliotheken aktualisieren |
| Bruch oder Wurzel statt Dezimalzahl | exaktes Ergebnis | [ctrl] [enter] |
| Zu wenige Stellen | Einstellung **Angezeigte Ziffern** | Abschnitt 7.4 |
| Ergebnis weicht von deinem ab | Rundung, andere Definition (Abschnitt 7.6), ein Druckfehler in der Aufgabe – oder ein Fehler der Funktion | Eingabe und Abschnitt 7.6 prüfen; bleibt der Unterschied, der eigenen sauberen Rechnung mehr trauen als der Funktion (Kapitel 9) |

Die Meldungen von **Zu wenig Argumente** bis **Bibliotheksvariable nicht gefunden** sind Fehlermeldungen des Rechners selbst; so lautet ihr Wortlaut im Referenzhandbuch und damit voraussichtlich im Calculator. Im Menü der Datei erscheinen sie mit Nummer und in der Übersetzung der Datei, die zum Teil anders formuliert ist: Dort steht zum Beispiel **Fehler 930: Zu wenige Argumente** statt **Zu wenig Argumente**.

## 8.4 Der Rechner rechnet endlos

1. Drücke [esc]. Auf einer Calculator-Seite beendet [esc] laut Handbuch auch laufende Berechnungen. Im Menü der Datei (**esc = abbrechen**) führt [esc] zurück, sobald der Rechner mit der Rechnung fertig ist – eine laufende Rechnung kann die Datei selbst voraussichtlich nicht unterbrechen (ungetestet). Rechnet er endlos: Schritt 2.

2. Hilft das nicht: Halte [⌂on] gedrückt und drücke mehrmals [enter].

   **Du siehst:** eine Meldung des Rechners; die Rechnung ist abgebrochen.

3. Reagiert der Rechner gar nicht mehr: Auf der Rückseite sitzt eine Reset-Taste (bei der 1. Generation laut Handbuch nicht bei jedem Gerät). Die Handbücher beschreiben nur, dass **langes** Drücken (mindestens 4 Sekunden) den Rechner in den Tiefschlaf versetzt, aus dem ihn [⌂on] (4 Sekunden halten) oder das USB-Kabel weckt. Was ein kurzer Druck bewirkt, steht dort nicht; üblicherweise startet der Rechner dann neu – nicht geprüft. Nicht Gespeichertes geht dabei verloren.

## 8.5 Von vorne anfangen

![Seite Selbsttest / Installation](img/werkzeug.png)

*Bild:* **Selbsttest / Installation.** Unten der Stand: installierte Funktionen, letzter Selbsttest, Version. (Darstellung am PC nachgebildet)

**Nur die Einrichtung wiederholen:** Hauptmenü > **Selbsttest / Installation** > **Neu installieren**, die Frage **Alles neu installieren?** mit [enter] bejahen, warten, [ctrl] [S].

**Nur den Selbsttest wiederholen:** dieselbe Seite, **Selbsttest starten**.

**Änderungen verwerfen:** [ctrl] [W] und **Nein** – das Dokument bleibt, wie es zuletzt gespeichert wurde.

**Ganz neu:** Datei am Rechner löschen ([⌂on] [2], markieren, [del], **Ja**) und nach Kapitel 2 neu übertragen. Liegt sie in `MyLib`, danach die Bibliotheken aktualisieren.

<a id="k9"></a>

# 9 Ehrlicher Stand: was geprüft ist und was nicht

Diese Bibliothek wurde am PC entwickelt und geprüft, nicht auf einem echten Rechner. Damit du einschätzen kannst, wie weit du ihr trauen darfst, steht hier genau, was geprüft wurde – und was nicht.

## 9.1 Was am PC geprüft wurde

- **Nur belegte Sprache.** Jede Funktion ist in einem kleinen, vorsichtigen Ausschnitt der Basic-Sprache des Rechners geschrieben, den das Referenzhandbuch ausdrücklich beschreibt. Ein Prüfprogramm weist alles zurück, was darüber hinausgeht.
- **Nachgebauter Rechner.** Ein eigens geschriebenes PC-Programm (ein „Emulator“, der das dokumentierte Verhalten des Rechners nachbildet) führt genau die Funktionstexte aus, die auch in deiner Datei stecken. Wo das Handbuch ein Verhalten nicht festlegt, verweigert er die Rechnung, statt zu raten.
- **Unabhängig berechnete Sollwerte.** Für jede Funktion gibt es Prüfaufgaben, deren richtige Ergebnisse getrennt davon mit anderer Software berechnet wurden – darunter typische Lehrbuch-Beispiele.
- **Zweite Prüfung – noch nicht vollständig.** Vorgesehen ist, jede Funktion in einem zweiten, unabhängigen Durchgang mit eigenen Aufgaben nachzuprüfen. Stand dieser Ausgabe: geschehen für 242 von 278 Funktionen.
- **Deshalb besonders wichtig:** Solange die Prüfungen am PC nicht vollständig sind, zählen dein Selbsttest (Abschnitt 9.3) und deine eigene Kontrolle jedes Ergebnisses umso mehr.
- **Das Menü.** Das Programm für Einrichtung, Selbsttest und Menü läuft am PC in einer Testumgebung, die den Rechner nachstellt. Daraus stammen die Bildschirmbilder dieser Anleitung.
- **Selbsttest an Bord.** Ein Teil der Prüfaufgaben ist in die Datei eingebaut und läuft bei der Einrichtung auf deinem Rechner.

## 9.2 Was nicht geprüft wurde

- **Kein Lauf auf einem echten Gerät.** Weder die Datei noch eine einzelne Funktion ist vor der Auslieferung auf einem echten Rechner oder in der Computer-Software des Herstellers gelaufen.
- **Der Emulator ist eine Lesart der Handbücher.** Rechnet der Rechenkern des Rechners in einem Detail anders, als das Handbuch vermuten lässt, bemerkt die PC-Prüfung das nicht – wohl aber der Selbsttest auf deinem Rechner.
- **Die Art, wie die Datei ihre Funktionen einbaut,** ist durch veröffentlichte Dateien anderer für ältere Betriebssysteme belegt, für 4.5 bis 6.x nur mittelbar. Deshalb probiert die Datei vier Schreibweisen (A bis D) und meldet, welche dein Gerät annimmt.
- **Die Übertragungswege unter Linux** und **alle Tastenfolgen** dieser Anleitung: aus Handbüchern, Programmcode und Erfahrungsberichten zusammengetragen, nicht selbst ausprobiert.
- **Dauer, Schrift und Zeilenumbruch** am echten Bildschirm sind nicht bekannt.

> **Was das für dich heißt**
>
> Zeigt der Selbsttest **… von … OK** mit zwei gleichen Zahlen, haben die geprüften Funktionen auf deinem Gerät dieselben Ergebnisse geliefert wie am PC. Das ist ein gutes Zeichen, aber kein Beweis für jede denkbare Eingabe. Widerspricht ein Ergebnis deiner sauberen Handrechnung, kann auch die Funktion falsch sein – prüfe die Aufgabe dann auf einem anderen Weg nach.

<a id="k93"></a>

## 9.3 Den Bericht lesen

Den Bericht des letzten Selbsttests öffnest du jederzeit über Hauptmenü > **Selbsttest / Installation** > **Letzten Bericht anzeigen**; kopieren kannst du ihn wie in Abschnitt 3.4.

| Zeile im Bericht | Bedeutung |
|---|---|
| **Selbsttest: 14 von 17 OK** | Die wichtigste Zeile: so viele Prüfaufgaben stimmen. |
| **… von … Funktionen installiert** | Sind es weniger als alle, hat dein Gerät einzelne Funktionen abgelehnt. Welche, steht weiter unten unter **Fehler bei der Installation**. |
| **Variante A (…)** | In welcher Schreibweise dein Gerät die Funktionen angenommen hat (A bis D). Bei C oder D steht zusätzlich: **Achtung: ohne LibPub nur in diesem Dokument nutzbar.** |
| **Tabellenform: Matrix** | Wie Ergebnistabellen aufgebaut sind (Matrix oder Liste). |
| **LibPub: … von …** | So viele Funktionen sind als Bibliothek sichtbar (Kapitel 6). |
| **Gerät: …** | Technische Angaben zu deinem Rechner, darunter die Generation (**Gen. 1** oder **Gen. 2**). |
| **name: erwartet …, erhalten …** | Diese Funktion hat ein anderes Ergebnis geliefert als vorausberechnet. |
| **name: Fehler 260** | Diese Funktion hat mit einer Fehlernummer des Rechners abgebrochen. |
| **Zeichentest: …** | Vier Sonderzeichen. Siehst du statt der Zeichen Kästchen, kann dein Rechner diese Zeichen in der Datei nicht darstellen; die Texte der Datei kommen ohne sie aus, an den Ergebnissen ändert das nichts. |

<a id="kb"></a>

# A Anhang: Kurzreferenz der Tasten

Die Tastentabellen in den Handbüchern sind für beide Generationen gleich; daher ist anzunehmen, dass die Tasten gleich beschriftet sind. Unterschiede gibt es bei einigen Namen am Bildschirm; sie stehen unten in A.3.

## A.1 Die Tasten

| Taste | Aufgabe |
|---|---|
| [⌂on] | einschalten; bei eingeschaltetem Rechner: Startbildschirm (in den Handbüchern auch Hauptbildschirm oder Ausgangsbildschirm genannt) |
| [ctrl] | Zweitbelegung: das Zeichen oder die Funktion, die über einer Taste steht; Tastenkürzel |
| [⇧shift] | nächster Buchstabe groß; mit Pfeilen: markieren |
| [doc▾] | Dokumentmenü: Datei, Bearbeiten, Ansicht, Einfügen, Seitenlayout, Bibliotheken aktualisieren, Einstellungen & Status |
| [menu] | Menü der Anwendung, die gerade zu sehen ist (in der Datei `mathe`: das Menü der Datei) |
| [esc] | Menü oder Dialog schließen; auf einer Calculator-Seite laut Handbuch auch eine laufende Berechnung beenden (im Menü der Datei: Abschnitt 8.4) |
| [tab] | zum nächsten Eingabefeld |
| [enter] | ausführen, bestätigen, auswählen |
| [del] | das letzte Zeichen löschen |
| [var] | Liste der gespeicherten Variablen und Funktionen |
| [▴] [▾] [◂] [▸] · [Klick] | Ränder und Mitte des Touchpads: bewegen, auswählen |
| [Katalog] (Buch) | Katalog aller Befehle; Registerkarte [6]: Bibliotheken |
| [?!▸] · [π▸] | Paletten mit Satz- und Sonderzeichen beziehungsweise mit π, i, θ und weiteren Symbolen |
| [(−)] | Vorzeichen minus (nicht das Rechenzeichen) |
| [trig] · [eˣ] · [10ˣ] · [x²] · [^] | Winkelfunktionen, e-Funktion, Zehnerpotenz, Quadrat, Potenz |
| Scratchpad (Rechner-Symbol) | schnelle Nebenrechnung – eigene Variablen, kennt die Funktionen der Datei nicht |

## A.2 Tastenfolgen, die du in dieser Anleitung brauchst

| Tasten | Wirkung |
|---|---|
| [⌂on] [2] | Dateibrowser öffnen |
| [⌂on] [5] [4] | Status: Softwareversion, Akku, Speicher (im Dokument: [doc▾] [7] [4]) |
| [⌂on] [5] [2] | Dokumenteinstellungen: Angezeigte Ziffern, Winkel, Berechnungsmodus, CAS-Modus |
| [ctrl] [S] · [doc▾] [1] [4] | Dokument speichern |
| [doc▾] [1] [5] | Speichern unter (anderer Ordner) |
| [ctrl] [W] · [doc▾] [1] [3] | Dokument schließen |
| [doc▾] [1] [6] | markierte Datei an einen anderen Rechner senden |
| [doc▾] [4] [3] · [ctrl] [I] | Calculator-Seite einfügen · leere Seite einfügen |
| [ctrl] [◂] · [ctrl] [▸] | vorige · nächste Seite |
| [doc▾] [6] · [ctrl] [menu] | Bibliotheken aktualisieren (zwei im Handbuch genannte Wege, Abschnitt 6.2) |
| [ctrl] [enter] | Ergebnis als Dezimalzahl |
| [ctrl] [C] · [ctrl] [V] · [ctrl] [Z] | kopieren · einfügen · rückgängig |
| [⌂on] halten + [enter] mehrmals | hängende Berechnung abbrechen |
| [ctrl] [⌂on] | Rechner ausschalten (einschalten: [⌂on]) |
| im Dateibrowser: [menu] [1] · [menu] [7] · [del] | neuer Ordner · alle Ordner aufklappen · markierte Datei löschen |

Die Tasten für Sonderzeichen stehen in Abschnitt 5.3, die Tasten im Menü der Datei in Abschnitt 4.6.

## A.3 Was bei den beiden Generationen anders heißt

| Wo | 1. Generation (Betriebssystem bis 4.5) | 2. Generation (Betriebssystem 5 oder 6) |
|---|---|---|
| Startbildschirm, Taste [1] | **Neues Dokument** | **Neu** |
| Startbildschirm, Taste [2] | **Eigene Dateien** | **Durchsuchen** |
| Übertragung vom PC | TiLP (empfohlen), WebTILP als Ausweichweg, Computer-Software des Herstellers; nicht die Web-Anwendung des Herstellers | WebTILP, Computer-Software und Web-Anwendung des Herstellers; nicht TiLP |
| USB-Kennung (`lsusb`) | `0451:e012` | `0451:e022` |
| Im Bericht (**Gerät: …**) | **Gen. 1** | **Gen. 2** |

Quellen: die Handbücher des Herstellers zu beiden Generationen, das Handbuch seiner Computer-Software und das Referenzhandbuch, jeweils in deutscher Sprache.
