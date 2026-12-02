platform.apilevel = '2.0'
-- ============================================================================
-- MATHE - Lua front end of mathe.tns (first-generation handhelds with OS 4.5,
-- second-generation handhelds with OS 5.x/6.x)
--
-- One script, three jobs:
--   1. INSTALLER   defines every Basic function of the library in this
--                  document's problem through math.eval("Define LibPub ...")
--   2. SELF-TEST   runs the generated test set on the calculator and reports
--   3. GUIDED MODE German menus -> function list -> input form -> result table
--
-- Rules this file obeys (see src/lua/README.md):
--   * pure ASCII source, Lua 5.1; non-ASCII text is written as decimal escapes
--     or through the helper T("Men{ue}")
--   * only API calls documented for apiLevel 2.0 in the Lua scripting API
--     reference; "guide p.N" = printed page of that reference
--   * math.eval / math.evalStr are called ONLY from on.timer (never during
--     initialisation, on.restore or on.paint, guide p.27 and p.36); last
--     resort if no timer tick arrives for 3 s: from key events (see Q.ensure)
--   * the gc is used only inside on.paint; nothing is measured outside paint
--   * every event handler body runs under pcall; an error is painted, the
--     page never stays blank
-- ============================================================================

--@@DATA@@

local DATA = DATA
if type(DATA) ~= "table" then DATA = {} end
DATA.version = DATA.version or "0"
DATA.groups  = DATA.groups or {}
DATA.funcs   = DATA.funcs or {}
DATA.defs    = DATA.defs or {}
DATA.tests   = DATA.tests or {}

-- ----------------------------------------------------------------------------
-- 0. Constants and texts
-- ----------------------------------------------------------------------------
local CR     = "\13"             -- line end as stored by the device's program editor
local CMT    = "\194\169"        -- U+00A9  comment sign
local MINUS  = "\226\136\146"    -- U+2212  minus sign in math server results (guide p.36)
local EXPCH  = "\239\128\128"    -- U+F000  exponent marker "E" (guide p.36)
local IMAG   = "\239\128\175"    -- U+F02F  imaginary unit (guide p.35)

-- The guide (chapter 9) says nothing about which characters the fonts of the
-- handheld contain.  With ASCII_UI = true the app's own texts use only ASCII
-- punctuation ("-", "...", "|", "~") next to the German letters; set it to
-- false once the line "Zeichentest" of the report shows four characters
-- (and no boxes) on a real handheld.
local ASCII_UI = true
local ELL    = ASCII_UI and "..." or "\226\128\166"    -- U+2026  ellipsis
local APPROX = ASCII_UI and "~" or "\226\137\136"      -- U+2248  approximately equal
local DASH   = ASCII_UI and "-" or "\226\128\147"      -- U+2013  dash
local DOT    = ASCII_UI and "|" or "\194\183"          -- U+00B7  separator of key hints
local GLYPHS = "\226\128\147 \226\128\166 \194\183 \226\137\136"

local TICK          = 0.15       -- timer period in seconds (guide p.46: must be >= 0.01)
local BUDGET_MS     = 110        -- math-server work per timer tick (less than the period)
local RESTART_MS    = 1000       -- no tick for this long: timer.start is called again
local DEAD_TIMER_MS = 3000       -- no tick for this long although work waits: see Q.ensure
local DEAD_KEYS     = 2          -- ... and this many key presses since the last tick
local DEAD_WORK_MS  = 1000       -- last resort: math-server work per key press
local DEAD_GRACE_MS = 400        -- last resort: a timer started this recently may still tick
local MAX_PER_TICK  = 12         -- upper limit of work items per tick
local AUTO_SELFTEST = true       -- run the self-test right after an installation
local SIG_DIGITS    = 10         -- decimals are shown with at most this many digits
local MAX_SAVED     = 40         -- failures kept with all details (report, saved state)
local MAX_INPUT     = 200        -- characters per input field
local PROBE_NAME    = "zzmprobe" -- temporary function used to test the install variants

-- u8 helper: T("Men{ue}") -> "Men\195\188"
local UMAP = {
  ae = "\195\164", oe = "\195\182", ue = "\195\188",
  Ae = "\195\132", Oe = "\195\150", Ue = "\195\156", ss = "\195\159",
  dots = ELL, dash = DASH, dot = DOT, approx = APPROX, div = "\195\183",
}
local function T(s)
  return (s:gsub("{(%a+)}", UMAP))
end

local TXT = {
  -- start
  bootHead     = T"Einen Moment {dots}",
  bootBody     = T"Die Bibliothek wird gepr{ue}ft. Bitte warten.",
  bootStuck    = T"Wenn sich 10 Sekunden lang nichts {ae}ndert: enter dr{ue}cken.",
  noData       = T"Diese Datei enth{ae}lt keine Funktionen.",
  -- installation and self-test progress
  instTitle    = T"MATHE {dash} Einrichtung",
  instHead     = "Willkommen!",
  instBody     = "Die Rechenfunktionen werden jetzt in dieses Dokument eingebaut.",
  instTime     = T"Das dauert einige Minuten und ist nur beim ersten Mal n{oe}tig.",
  instWait     = T"Bitte warten, nichts dr{ue}cken.",
  deadWait     = T"Bitte enter immer wieder dr{ue}cken, bis der Balken voll ist.",
  deadBoot     = T"Bitte enter noch einmal dr{ue}cken.",
  deadBusy     = T"Bitte enter dr{ue}cken.",
  instProbe    = T"Ger{ae}t wird gepr{ue}ft {dots}",
  instWord     = "Installieren",
  instStep     = "Schritt 1 von 2: Installieren",
  progCount    = "%d/%d",
  testTitle    = T"MATHE {dash} Selbsttest",
  testHead     = "Selbsttest",
  testBody     = T"Jetzt wird gepr{ue}ft, ob alle Funktionen richtig rechnen.",
  testWait     = "Bitte warten.",
  testStep     = "Schritt 2 von 2: Selbsttest",
  progFails    = "%d Fehler bisher",
  footCancel   = "esc = abbrechen",
  footSkip     = T"esc = {ue}berspringen",
  -- finished
  doneTitleOk  = T"MATHE {dash} fertig eingerichtet",
  doneTitleBad = T"MATHE {dash} bitte lesen",
  doneTitleCan = T"MATHE {dash} abgebrochen",
  doneInstOk   = "%d Funktionen sind installiert.",
  doneInstBad  = "Nur %d von %d Funktionen installiert!",
  doneInstNone = "Die Installation hat nicht funktioniert.",
  doneNoneNext = T"Bitte das Dokument schlie{ss}en, den Rechner neu starten und das Dokument noch einmal {oe}ffnen. Hilft das nicht: den Bericht ansehen.",
  doneCancel   = "Installation abgebrochen (%d von %d)",
  doneKeep     = T"Neuinstallation abgebrochen {dash} die vorhandenen Funktionen bleiben erhalten.",
  doneResume   = "enter = jetzt fertig installieren",
  doneLater    = T"esc = Hauptmen{ue} (sp{ae}ter: Selbsttest / Installation > Neu installieren)",
  doneMissing  = "Es fehlen noch %d Funktionen.",
  doneSave     = "Jetzt speichern: ctrl + S",
  doneNext     = T"Danach enter dr{ue}cken: Hauptmen{ue}",
  doneNextBad  = T"Danach enter dr{ue}cken: Bericht ansehen",
  doneCalc     = T"Rechnen ohne Men{ue}: neue Seite mit doc > Einf{ue}gen > Calculator, dort z. B. %s eintippen.",
  doneInfo     = "Info: Variante %s, Tabellen als %s",
  doneLib      = ", LibPub %d/%d",
  doneReport   = "Bitte den Bericht ansehen.",
  doneFootOk   = T"enter = Hauptmen{ue}",
  doneFootBad  = T"enter = Bericht {dot} esc = Hauptmen{ue}",
  doneFootCan  = T"enter = fertig installieren {dot} esc = Hauptmen{ue}",
  footScroll   = T" {dot} Pfeile = bl{ae}ttern",
  -- self-test summary and report
  testSum      = "Selbsttest: %d von %d OK",
  testCancel   = T"Selbsttest abgebrochen: %d von %d gepr{ue}ft, %d OK",
  testNever    = "Selbsttest: noch nicht gelaufen",
  testNoTests  = "Selbsttest: keine Tests vorhanden",
  repTitle     = "Bericht",
  repFailTest  = "Fehler im Selbsttest",
  repFailInstH = "Fehler bei der Installation",
  repLegend    = "Buchstabe = Variante, Zahl = Fehlercode",
  repDev       = T"Ger{ae}t: %s",
  repInstSum   = "%d von %d Funktionen installiert",
  repInstCancel = "Installation wurde abgebrochen.",
  repVariant   = "Variante %s (%s)",
  repVarNone   = "Variante: unbekannt",
  repForm      = "Tabellenform: %s",
  repFormNote  = "Tabellen-Probe lieferte: %s",
  repNoLib     = T"Achtung: ohne LibPub nur in diesem Dokument nutzbar.",
  repLib       = "LibPub: %d von %d",
  repLibWarn   = T"Achtung: nicht alle Funktionen sind als Bibliothek (LibPub) sichtbar. In anderen Dokumenten fehlen sie vielleicht.",
  repLibNone   = T"LibPub: nicht pr{ue}fbar (%s)",
  noLib        = T"Hinweis: Auf diesem Ger{ae}t sind die Funktionen nur in diesem Dokument nutzbar (kein LibPub).",
  repFailInst  = "%s: Fehler %s",
  repFailErr   = "%s: Fehler %s",
  repFailVal   = "%s: erwartet %s, erhalten %s",
  repMore      = T"{dots} und %d weitere",
  repTell      = T"Die genannten Funktionen nicht verwenden; die {ue}brigen sind nutzbar.",
  repTellCopy  = T"ctrl + C kopiert den ganzen Bericht (einf{ue}gen mit ctrl + V, z. B. in Notes).",
  repXset      = T"Achtung: x hat einen Wert. Erst x l{oe}schen (DelVar x), dann den Selbsttest wiederholen.",
  repGlyphs    = T"Zeichentest: %s (4 Zeichen, K{ae}stchen = fehlt)",
  repFoot      = T"Pfeile = bl{ae}ttern {dot} ctrl + C = kopieren {dot} esc",
  formMatrix   = "Matrix",
  formList     = "Liste",
  formUnknown  = "unbekannt",
  -- main menu
  menuTitle    = T"MATHE {dash} Hauptmen{ue}",
  mSearch      = "Suche",
  mTools       = "Selbsttest / Installation",
  mHelp        = "Hilfe",
  mOther       = "Weitere Funktionen",
  menuFoot     = T"enter = {oe}ffnen {dot} Buchstaben tippen = Suche",
  menuNoGroup  = "Kapitel %s gibt es nicht.",
  -- function lists and search
  listFoot     = T"enter = {oe}ffnen {dot} esc = zur{ue}ck {dot} abc = Suche",
  searchTitle  = "Suche",
  searchLabel  = "Suche:",
  searchHint   = "Buchstaben tippen, z. B. zins",
  searchFoot   = T"enter = {oe}ffnen {dot} del = l{oe}schen {dot} esc = zur{ue}ck",
  noMatch      = "Keine Funktion gefunden.",
  -- form
  formFoot     = T"enter = rechnen {dot} ctrl + del = leeren {dot} esc = zur{ue}ck",
  callLabel    = "Aufruf: ",
  noParams     = T"Keine Eingabe n{oe}tig {dash} enter = rechnen",
  errEmpty     = T"Feld %s ist leer (gesuchte Gr{oe}{ss}e: x)",
  errComma     = "Feld %s: Punkt statt Komma verwenden (0.5)",
  errList      = "Feld %s: Liste in { } schreiben, z. B. {1,2,3}",
  errMatrix    = "Feld %s: Matrix in [ ] schreiben, z. B. [1,2;3,4]",
  copied       = "Aufruf kopiert (ctrl + V im Calculator)",
  copiedRep    = "Bericht kopiert",
  -- description of one function
  infoTitle    = T"%s {dash} Beschreibung",
  infoParams   = "Eingaben",
  infoExample  = "Beispiel",
  infoParam    = "%s: %s",
  infoEg       = " (z. B. %s)",
  infoDec      = "Dezimalzahlen mit Punkt schreiben: 0.5 (nicht 0,5)",
  infoCalc     = "Im Calculator: %s",
  -- result
  resTitle     = T"%s {dash} Ergebnis",
  busy         = T"Rechne {dots}",
  resLabel     = "Ergebnis",
  resFoot      = T"esc = zur{ue}ck {dot} ctrl + C = Aufruf kopieren",
  resFootScroll = T"Pfeile = bl{ae}ttern {dot} esc = zur{ue}ck",
  resFootGrid  = T"Pfeile = bl{ae}ttern {dot} tab = Dezimal/Exakt {dot} esc",
  resFootCols  = T"Pfeile rechts/links = weitere Spalten {dot} esc",
  resFootColsDec = T"rechts/links = Spalten {dot} tab = Dezimal/Exakt {dot} esc",
  gridCols     = "Spalten %d-%d von %d",
  gridCol      = "Spalte %d von %d",
  gridRounded  = "Zahlen auf %d Stellen gerundet.",
  resEmptyStr  = "(leerer Text)",
  notInstalled = T"Die Funktion %s ist nicht installiert. Bitte im Hauptmen{ue} unter Selbsttest / Installation neu installieren.",
  errNoResult  = "Kein Ergebnis erhalten.",
  errFmt       = "Fehler %d: %s",
  errUnknown   = T"Fehler %d {dash} Eingabe pr{ue}fen",
  errGeneric   = T"Fehler {dash} Eingabe pr{ue}fen",
  errHint      = T"esc = zur{ue}ck zum Formular, dann die Eingabe pr{ue}fen.",
  -- x has a value
  xTitle       = "x hat einen Wert",
  xText        = T"x hat einen Wert {dash} enter l{oe}scht x (DelVar x)",
  xWhy         = T"Die gesuchte Gr{oe}{ss}e x darf keinen Wert haben, sonst kann nicht nach x gerechnet werden.",
  xFoot        = T"enter = x l{oe}schen und rechnen {dot} esc = abbrechen",
  xStill       = T"x konnte nicht gel{oe}scht werden.",
  -- self-test / installation menu
  toolsTitle   = "Selbsttest / Installation",
  tTest        = "Selbsttest starten",
  tInstall     = "Neu installieren",
  tReport      = "Letzten Bericht anzeigen",
  toolsFoot    = T"enter = w{ae}hlen {dot} esc = zur{ue}ck",
  stInstalled  = "Installiert: %d von %d Funktionen",
  stMissing    = T"%d Funktionen fehlen {dash} siehe Bericht",
  stMissing1   = T"1 Funktion fehlt {dash} siehe Bericht",
  stVersion    = "Version %s",
  -- question before a re-installation
  cfTitle      = "Neu installieren?",
  cfHead       = "Alles neu installieren?",
  cfText       = T"Alle Funktionen werden noch einmal in dieses Dokument eingebaut und danach gepr{ue}ft. Das dauert einige Minuten.",
  cfYes        = "enter = ja, neu installieren",
  cfNo         = T"esc = nein, zur{ue}ck",
  cfFoot       = T"enter = ja {dot} esc = nein",
  -- help, scrolling pages
  helpTitle    = "Hilfe",
  scrollFoot   = T"Pfeile = bl{ae}ttern {dot} esc = zur{ue}ck",
  -- Lua error
  errTitle     = T"MATHE {dash} Programmfehler",
  errIntro     = "Es ist ein Fehler aufgetreten.",
  errTell      = "Meldung:",
  errFoot      = T"esc = Hauptmen{ue}",
  -- tool palette (menu key)
  pMenu        = T"Hauptmen{ue}",
  pSearch      = "Suche",
  pHelp        = "Hilfe",
  pInfo        = "Beschreibung der Funktion",
  pBox2        = "Installation",
  pTest        = "Selbsttest",
  pInstall     = "Neu installieren",
  pReport      = "Bericht",
}

local VARIANT_LETTER = { "A", "B", "C", "D" }
local VARIANT_TEXT = {
  "LibPub, mehrzeilig mit Hilfetext",
  "LibPub, einzeilig",
  "ohne LibPub, mehrzeilig",
  "ohne LibPub, einzeilig",
}

-- German texts for the math server error numbers (the device's reference
-- guide, "Error Codes and Messages" / "Fehlercodes und -meldungen")
local ERR = {
  [10]   = "Funktion ergab keinen Wert",
  [20]   = T"Test ergab nicht wahr oder falsch (hat eine Variable keinen Wert?)",
  [40]   = "Argumentfehler",
  [50]   = "Argumente passen nicht zusammen",
  [60]   = "Argument muss Wahrheitswert oder ganze Zahl sein",
  [70]   = "Argument muss eine Dezimalzahl sein",
  [90]   = "Argument muss eine Liste sein",
  [100]  = "Argument muss eine Matrix sein",
  [130]  = "Argument muss ein Text in \"...\" sein",
  [140]  = "Argument muss ein Variablenname sein",
  [160]  = "Argument muss ein Ausdruck sein",
  [170]  = "Untere Grenze muss kleiner als die obere sein",
  [180]  = "Abbruch",
  [190]  = T"Zirkul{ae}re Definition",
  [200]  = T"Bedingung ung{ue}ltig",
  [210]  = T"Ung{ue}ltiger Datentyp",
  [220]  = T"Abh{ae}ngiger Grenzwert",
  [230]  = T"Dimension: Index ung{ue}ltig",
  [235]  = "Dimensionsfehler: zu wenige Elemente",
  [240]  = T"Dimensionsfehler: Gr{oe}{ss}en passen nicht zusammen",
  [250]  = "Division durch Null",
  [260]  = "Bereichsfehler: Wert nicht erlaubt",
  [270]  = "Variablenname doppelt vergeben",
  [290]  = "Zu EndTry fehlt die Else-Anweisung",
  [295]  = "Zu viele Iterationen",
  [300]  = "Liste oder Matrix mit 2 oder 3 Elementen erwartet",
  [310]  = "nSolve braucht eine Gleichung mit einer Variablen",
  [320]  = "Gleichung oder Ungleichung erwartet",
  [345]  = "Einheiten passen nicht zusammen",
  [350]  = T"Index nicht im g{ue}ltigen Bereich",
  [380]  = "Kein vorheriges Ergebnis (Ans)",
  [390]  = T"Zuweisung ung{ue}ltig",
  [400]  = T"Zuweisungswert ung{ue}ltig",
  [410]  = T"Befehl ung{ue}ltig",
  [430]  = T"Ung{ue}ltig f{ue}r die aktuellen Einstellungen",
  [435]  = T"Sch{ae}tzwert ung{ue}ltig",
  [440]  = T"Malzeichen fehlt: 2*x statt 2x schreiben",
  [450]  = T"In einer Funktion nicht zul{ae}ssig",
  [490]  = T"Im Try-Block ung{ue}ltig",
  [510]  = T"Liste oder Matrix ung{ue}ltig",
  [550]  = T"Nur in Funktion oder Programm g{ue}ltig",
  [560]  = T"Nur in einer Schleife g{ue}ltig",
  [565]  = T"Nur in einem Programm g{ue}ltig",
  [570]  = T"Ung{ue}ltiger Pfadname",
  [575]  = T"Polarkomplex ung{ue}ltig",
  [580]  = T"Programmaufruf ung{ue}ltig",
  [600]  = T"Tabelle ung{ue}ltig",
  [605]  = T"Verwendung der Einheiten ung{ue}ltig",
  [610]  = T"Variablenname in Local ung{ue}ltig",
  [620]  = T"Variablen- oder Funktionsname ung{ue}ltig",
  [630]  = T"Variablenverweis ung{ue}ltig",
  [640]  = T"Vektorsyntax ung{ue}ltig",
  [665]  = T"Matrix nicht diagonalisierbar",
  [670]  = "Zu wenig Speicher",
  [672]  = "Ressourcen ausgelastet",
  [673]  = "Ressourcen ausgelastet",
  [680]  = "Klammer ( fehlt",
  [690]  = "Klammer ) fehlt",
  [700]  = T"Anf{ue}hrungszeichen \" fehlt",
  [710]  = "Klammer ] fehlt",
  [720]  = "Klammer } fehlt",
  [730]  = "Anfang oder Ende eines Blocks fehlt",
  [740]  = "Then im If-Block fehlt",
  [750]  = "Name ist keine Funktion und kein Programm",
  [765]  = T"Keine Funktionen ausgew{ae}hlt",
  [780]  = T"Keine L{oe}sung gefunden",
  [800]  = "Nicht-reelles Ergebnis",
  [830]  = T"{Ue}berlauf: Zahl zu gro{ss}",
  [850]  = "Programm nicht gefunden",
  [860]  = "Rekursion zu tief",
  [870]  = "Reservierter Name oder Systemvariable",
  [900]  = "Argumentfehler",
  [910]  = T"Syntaxfehler {dash} Eingabe pr{ue}fen",
  [920]  = "Text nicht gefunden",
  [930]  = "Zu wenige Argumente",
  [940]  = "Zu viele Argumente",
  [950]  = "Zu viele Indizes",
  [955]  = "Zu viele undefinierte Variablen",
  [960]  = "Variable ist nicht definiert",
  [965]  = "Betriebssystem nicht lizenziert",
  [970]  = T"Variable wird gerade verwendet",
  [980]  = T"Variable ist gesch{ue}tzt",
  [990]  = T"Ung{ue}ltiger Variablenname",
  [1000] = "Fenstervariable nicht im Bereich",
  [1010] = "Zoom",
  [1020] = "Interner Fehler",
  [1030] = T"Zugriff auf gesch{ue}tzten Speicher",
  [1040] = T"Funktion braucht ein CAS-Ger{ae}t",
  [1045] = T"Operator braucht ein CAS-Ger{ae}t",
  [1050] = T"Merkmal braucht ein CAS-Ger{ae}t",
  [1060] = "Eingabe muss eine Zahl sein",
  [1070] = T"Argument der Winkelfunktion zu gro{ss}",
  [1080] = T"Ans wird hier nicht unterst{ue}tzt",
  [1090] = "Funktion ist nicht definiert",
  [1100] = "Nicht-reelle Berechnung",
  [1110] = T"Ung{ue}ltige Grenzen",
  [1120] = "Kein Vorzeichenwechsel",
  [1130] = "Argument darf keine Liste oder Matrix sein",
  [1140] = "Argumentfehler: Polynom erwartet",
  [1150] = "Argumentfehler: Polynome erwartet",
  [1160] = T"Bibliotheks-Pfadname ung{ue}ltig",
  [1170] = T"Verwendung des Bibliotheks-Pfadnamens ung{ue}ltig",
  [1180] = T"Bibliotheks-Variablenname ung{ue}ltig",
  [1190] = "Bibliotheks-Dokument nicht gefunden",
  [1200] = "Bibliotheksvariable nicht gefunden",
  [1210] = T"Unzul{ae}ssiger Name f{ue}r Bibliothekskurzform",
  [1220] = T"Bereichsfehler: nur reelle Funktionen",
  [1230] = "Bereichsfehler: nur im Bogenma\195\159",
  [1250] = "Argumentfehler: lineares Gleichungssystem erwartet",
  [1260] = "Argumentfehler: Ausdruck in einer Variablen erwartet",
  [1270] = "Argumentfehler: Ordnung muss 1 oder 2 sein",
  [1280] = "Argumentfehler: Polynom in entwickelter Form erwartet",
  [1290] = "Argumentfehler: Polynom in einer Variablen erwartet",
  [1300] = "Argumentfehler: Koeffizienten m\195\188ssen Zahlen sein",
  [1310] = "Argumentfehler: Funktion konnte nicht ausgewertet werden",
}

-- colours (r, g, b)
local C = {
  white   = { 255, 255, 255 },
  fg      = { 0, 0, 0 },
  dim     = { 95, 95, 95 },
  line    = { 170, 170, 170 },
  grid    = { 226, 226, 226 },
  bar     = { 28, 72, 130 },
  barInfo = { 205, 220, 245 },
  footBg  = { 236, 236, 236 },
  selBg   = { 200, 222, 255 },
  accent  = { 20, 70, 150 },
  ok      = { 0, 120, 0 },
  bad     = { 190, 0, 0 },
  warn    = { 165, 85, 0 },
  dec     = { 0, 90, 160 },
  panel   = { 246, 246, 236 },
  focusBg = { 255, 255, 222 },
  thumb   = { 120, 120, 120 },
}

-- fonts: family "sansserif", sizes 7/9/10/11/12 only (guide p.31)
local FONTS = {
  title  = { "sansserif", "b", 10 },
  body   = { "sansserif", "r", 10 },
  bold   = { "sansserif", "b", 10 },
  small  = { "sansserif", "r", 9 },
  smallb = { "sansserif", "b", 9 },
  tiny   = { "sansserif", "r", 7 },
  big    = { "sansserif", "b", 12 },
}

-- ----------------------------------------------------------------------------
-- 1. UTF-8 helpers
-- ----------------------------------------------------------------------------
local U = {}

-- array of the UTF-8 characters of s (broken sequences become single bytes)
function U.chars(s)
  local out = {}
  if type(s) ~= "string" then return out end
  local i, n = 1, #s
  while i <= n do
    local b = s:byte(i)
    local len = 1
    if b >= 240 and b < 248 then len = 4
    elseif b >= 224 and b < 240 then len = 3
    elseif b >= 192 and b < 224 then len = 2 end
    if i + len - 1 > n then len = 1 end
    for k = 1, len - 1 do
      local cb = s:byte(i + k)
      if cb < 128 or cb > 191 then len = 1; break end
    end
    out[#out + 1] = s:sub(i, i + len - 1)
    i = i + len
  end
  return out
end

function U.len(s)
  return #U.chars(s)
end

-- substring by character positions (like string.sub, negative = from the end)
function U.sub(s, i, j)
  local ch = U.chars(s)
  local n = #ch
  i = i or 1
  j = j or n
  if i < 0 then i = n + i + 1 end
  if j < 0 then j = n + j + 1 end
  if i < 1 then i = 1 end
  if j > n then j = n end
  if i > j then return "" end
  return table.concat(ch, "", i, j)
end

-- UTF-8 encoding of one code point (same result as string.uchar, guide p.44)
function U.char(code)
  if type(code) ~= "number" or code < 0 then return "" end
  code = math.floor(code)
  if code < 128 then
    return string.char(code)
  elseif code < 2048 then
    return string.char(192 + math.floor(code / 64), 128 + code % 64)
  elseif code < 65536 then
    return string.char(224 + math.floor(code / 4096), 128 + math.floor(code / 64) % 64, 128 + code % 64)
  elseif code < 1114112 then
    return string.char(240 + math.floor(code / 262144), 128 + math.floor(code / 4096) % 64,
                       128 + math.floor(code / 64) % 64, 128 + code % 64)
  end
  return ""
end

-- removes ASCII white space at both ends (never touches bytes >= 128)
function U.trim(s)
  return (tostring(s):match("^[ \t\r\n]*(.-)[ \t\r\n]*$"))
end

local FOLD = {
  ["\195\164"] = "a", ["\195\182"] = "o", ["\195\188"] = "u",
  ["\195\132"] = "a", ["\195\150"] = "o", ["\195\156"] = "u", ["\195\159"] = "ss",
}
-- lower case without umlauts, for searching ("Fl\195\164che" -> "flache")
function U.fold(s)
  s = tostring(s):lower()
  return (s:gsub("\195[\132\150\156\159\164\182\188]", FOLD))
end

-- true if s is well-formed UTF-8
function U.valid(s)
  if type(s) ~= "string" then return false end
  local ch = U.chars(s)
  for i = 1, #ch do
    local c = ch[i]
    if #c == 1 and c:byte() >= 128 then return false end
  end
  return true
end

-- true for one character of U.chars that may be typed into a field: a
-- complete UTF-8 character, no control character (keeps bytes of a broken
-- sequence away from gc:drawString and the math server)
function U.typeable(c)
  if type(c) ~= "string" or c == "" then return false end
  local b = c:byte()
  if b < 32 or b == 127 then return false end
  if #c == 1 and b >= 128 then return false end
  return true
end

-- text of the library data as it is drawn: with ASCII_UI the typographic
-- characters (dashes, ellipsis) are replaced by ASCII ones
local dspCache = {}
local function dsp(s)
  if s == nil then return "" end
  if not ASCII_UI then return tostring(s) end
  local r = dspCache[s]
  if r then return r end
  r = tostring(s)
  if r:find("\226", 1, true) then
    r = r:gsub("\226\128[\147\148]", "-")
    r = r:gsub("\226\128\166", "...")
    r = r:gsub("\226\137\136", "~")
  end
  dspCache[s] = r
  return r
end

-- ----------------------------------------------------------------------------
-- 2. Parser for result strings of the math server
-- ----------------------------------------------------------------------------
local P = {}

-- index of the bracket (or quote) that closes the one at position i, or nil
function P.closing(t, i)
  local n = #t
  local c = t:sub(i, i)
  if c == '"' then
    local j = i + 1
    while j <= n do
      if t:sub(j, j) == '"' then
        if t:sub(j + 1, j + 1) == '"' then j = j + 2 else return j end
      else
        j = j + 1
      end
    end
    return nil
  end
  local depth, j = 0, i
  while j <= n do
    local ch = t:sub(j, j)
    if ch == '"' then
      local k = P.closing(t, j)
      if not k then return nil end
      j = k
    elseif ch == "(" or ch == "[" or ch == "{" then
      depth = depth + 1
    elseif ch == ")" or ch == "]" or ch == "}" then
      depth = depth - 1
      if depth <= 0 then return j end
    end
    j = j + 1
  end
  return nil
end

-- splits t at every top-level sep (outside strings and brackets)
function P.split(t, sep)
  local out, depth, start, j, n = {}, 0, 1, 1, #t
  while j <= n do
    local ch = t:sub(j, j)
    if ch == '"' then
      local k = P.closing(t, j)
      if not k then break end
      j = k
    elseif ch == "(" or ch == "[" or ch == "{" then
      depth = depth + 1
    elseif ch == ")" or ch == "]" or ch == "}" then
      if depth > 0 then depth = depth - 1 end
    elseif ch == sep and depth == 0 then
      out[#out + 1] = t:sub(start, j - 1)
      start = j + 1
    end
    j = j + 1
  end
  out[#out + 1] = t:sub(start)
  return out
end

function P.isQuoted(t)
  return #t >= 2 and t:sub(1, 1) == '"' and P.closing(t, 1) == #t
end

-- "text" -> text (doubled quotes become single ones); other strings unchanged
function P.unquote(t)
  if type(t) ~= "string" then return "" end
  if P.isQuoted(t) then
    return (t:sub(2, -2):gsub('""', '"'))
  end
  return t
end

local function parseCells(parts)
  local cells = {}
  for i = 1, #parts do
    local c = U.trim(parts[i])
    if P.isQuoted(c) then
      cells[i] = { text = P.unquote(c), str = true }
    else
      cells[i] = { text = c }
    end
  end
  return cells
end

local function matrixRows(inner)
  local u = U.trim(inner)
  if u == "" then return {} end
  if u:sub(1, 1) == "[" then
    -- [[a,b][c,d]]
    local rows, j, n, good = {}, 1, #u, true
    while j <= n do
      local ch = u:sub(j, j)
      if ch == "[" then
        local k = P.closing(u, j)
        if not k then good = false; break end
        rows[#rows + 1] = parseCells(P.split(u:sub(j + 1, k - 1), ","))
        j = k + 1
      elseif ch == " " or ch == "," or ch == ";" or ch == "\n" or ch == "\r" then
        j = j + 1
      else
        good = false
        break
      end
    end
    if good and #rows > 0 then return rows end
  end
  -- [a,b;c,d]
  local rows = {}
  local parts = P.split(u, ";")
  for i = 1, #parts do
    rows[i] = parseCells(P.split(parts[i], ","))
  end
  return rows
end

-- parses a result string; never raises
--   { kind = "none" | "str" | "list" | "matrix" | "expr", text = ..., items = {cells}, rows = {{cells}} }
--   cell = { text = ..., str = true when it was a quoted string }
function P.parse(s)
  if type(s) ~= "string" then return { kind = "none", text = "" } end
  local t = U.trim(s)
  if t == "" then return { kind = "none", text = "" } end
  local first = t:sub(1, 1)
  if first == '"' and P.isQuoted(t) then
    return { kind = "str", text = P.unquote(t) }
  end
  if first == "{" and P.closing(t, 1) == #t then
    local inner = U.trim(t:sub(2, -2))
    local items = {}
    if inner ~= "" then items = parseCells(P.split(inner, ",")) end
    return { kind = "list", items = items, text = t }
  end
  if first == "[" and P.closing(t, 1) == #t then
    return { kind = "matrix", rows = matrixRows(t:sub(2, -2)), text = t }
  end
  return { kind = "expr", text = t }
end

-- "2837.04", "-1.5E-5" (the device's minus sign and exponent marker) -> Lua number, else nil
function P.number(s)
  if type(s) == "number" then return s end
  if type(s) ~= "string" then return nil end
  local t = s:gsub(MINUS, "-")
  t = t:gsub(EXPCH, "e")
  t = t:gsub("[ \t]", "")
  if not t:find("^[%+%-]?[%d%.]+[eE]?[%+%-]?%d*$") then return nil end
  if not t:find("%d") then return nil end
  return tonumber(t)
end

-- true for decimal real or complex numbers such as "0.5+0.866*i"
function P.numeric(s)
  if type(s) ~= "string" then return false end
  local t = s:gsub(MINUS, "-")
  t = t:gsub(EXPCH, "e")
  t = t:gsub(IMAG, "")
  if not t:find("%d") then return false end
  return t:find("^[%d%.eE%+%-%*%s%(%)]+$") ~= nil
end

-- display form of a result text: long decimal literals are rounded to
-- SIG_DIGITS (or digits) significant digits and the trailing point of
-- "2000." is dropped
function P.shorten(s, digits)
  if type(s) ~= "string" then return "" end
  digits = digits or SIG_DIGITS
  s = s:gsub("%d*%.%d+", function(m)
    local sig = m:gsub("%.", "")
    sig = sig:gsub("^0+", "")
    if #sig <= digits then return nil end
    local x = tonumber(m)
    if not x then return nil end
    local r = string.format("%." .. digits .. "g", x)
    if r:find("[eEnN]") then return nil end
    return r
  end)
  s = s:gsub("(%d)%.(%D)", "%1%2")
  s = s:gsub("(%d)%.$", "%1")
  return s
end

-- Lua number -> text with the device's minus sign and exponent marker
function P.fmtNum(x, sig)
  if type(x) ~= "number" then return tostring(x) end
  local s = string.format("%." .. (sig or SIG_DIGITS) .. "g", x)
  s = s:gsub("e([%+%-]?)0*(%d+)", function(sign, digits)
    return EXPCH .. ((sign == "-") and MINUS or "") .. digits
  end)
  s = s:gsub("^%-", MINUS)
  return s
end

-- label table: matrix whose first column holds strings, or (list form) a flat
-- list {"label",value,...} with K entries per row.  Returns {rows=, cols=} or nil
function P.asTable(pv, K, hinted)
  if type(pv) ~= "table" then return nil end
  if pv.kind == "matrix" then
    local rows = pv.rows
    if #rows == 0 then return nil end
    local cols = #rows[1]
    if cols < 2 then return nil end
    for i = 1, #rows do
      if #rows[i] ~= cols or not rows[i][1].str then return nil end
    end
    return { rows = rows, cols = cols }
  elseif pv.kind == "list" then
    local it = pv.items
    local function try(k)
      if k < 2 or #it == 0 or #it % k ~= 0 then return nil end
      local rows = {}
      for i = 1, #it, k do
        if not it[i].str then return nil end
        local r = {}
        for j = 0, k - 1 do r[j + 1] = it[i + j] end
        rows[#rows + 1] = r
      end
      return { rows = rows, cols = k }
    end
    if hinted then
      K = tonumber(K) or 2
      return try(K) or ((K ~= 2) and try(2)) or nil
    end
    local tab = try(2)
    if tab then
      for i = 1, #tab.rows do
        if tab.rows[i][2].str then return nil end
      end
    end
    return tab
  end
  return nil
end

-- true if expr contains the identifier name (outside string literals)
function P.hasIdent(expr, name)
  local s = tostring(expr):gsub('"[^"]*"', '""')
  for id in s:gmatch("[%a_][%w_]*") do
    if id:lower() == name then return true end
  end
  return false
end

-- ----------------------------------------------------------------------------
-- 3. Application state
-- ----------------------------------------------------------------------------
local S = {
  W = 0, H = 0,
  screen = "boot",      -- boot install done menu list form result xask tools confirm report help info
  frames = 0,           -- number of on.paint calls
  started = false,      -- start check finished
  err = nil,            -- { where =, msg = } of a caught Lua error
  msg = nil,            -- transient message shown in the footer
  hits = {},            -- clickable rectangles of the last frame
  ptr = { seen = false, moved = false },   -- pointer: see click()
  menu = { sel = 1, top = 1, num = "", numAt = nil },
  list = { title = "", items = {}, sel = 1, top = 1, search = false, filter = "" },
  form = nil,
  formCache = {},       -- last typed values per function name
  result = nil,
  xask = nil,
  tools = { sel = 1, top = 1 },
  rep = { src = {}, scroll = 0, max = 0, back = "tools" },
  help = { scroll = 0, max = 0, back = "menu" },
  info = nil,           -- description page of one function
  confirm = { back = "tools" },
  done = { scroll = 0, max = 0 },
  prog = { mode = "install" },
  inst = { phase = "idle", i = 0, n = 0, ok = 0, fails = {}, runFails = 0, counts = { 0, 0, 0, 0 },
           st = nil, err = nil, variant = nil, form = nil, formNote = nil, lib = nil, present = false,
           cancel = false, cancelled = false, resume = false, changed = false },
  test = { phase = "idle", i = 0, n = 0, ok = 0, fails = {}, more = {}, nfails = 0, cancel = false,
           cancelled = false, auto = false, xset = false },
  dev = nil,            -- device info line of the last report
  devShort = nil,       -- ... without data version and window size
  saved = nil,          -- state table handed over by on.restore
}

local App, Inst, Test, Guide, Rep, Paint, Screens = {}, {}, {}, {}, {}, {}, {}

local function refresh()
  -- guide p.41-42: invalidate() without arguments repaints the whole window
  pcall(function() platform.window:invalidate() end)
end

-- ----------------------------------------------------------------------------
-- 4. Math server wrapper: pcall, timer-only rule, error texts
-- ----------------------------------------------------------------------------
local MS = { inTimer = false, calls = 0 }

-- math.eval (guide p.35-36): Lua value on success; nil, errorNumber on error;
-- nil, "incompatible data type." for symbolic results
function MS.eval(expr)
  if not MS.inTimer then return nil, "nur im Timer erlaubt" end
  if type(math.eval) ~= "function" then return nil, "math.eval fehlt" end
  MS.calls = MS.calls + 1
  local ok, r, e = pcall(math.eval, expr)
  if not ok then return nil, "Lua: " .. tostring(r) end
  return r, e
end

-- math.evalStr (guide p.36): string on success; nothing for commands without a
-- result; nil, errorNumber on error
function MS.evalStr(expr)
  if not MS.inTimer then return nil, "nur im Timer erlaubt" end
  if type(math.evalStr) ~= "function" then return nil, "math.evalStr fehlt" end
  MS.calls = MS.calls + 1
  local ok, r, e = pcall(math.evalStr, expr)
  if not ok then return nil, "Lua: " .. tostring(r) end
  if type(r) == "number" then r = tostring(r) end
  if type(r) ~= "string" then return nil, e end
  return r, e
end

-- type of a variable: "FUNC", "NONE", "NUM" ... (upper case, no quotes) or nil
function MS.typeOf(name)
  local r = MS.evalStr("getType(" .. name .. ")")
  if type(r) ~= "string" then r = MS.eval("getType(" .. name .. ")") end
  if type(r) ~= "string" then return nil end
  r = U.trim(P.unquote(U.trim(r))):upper()
  if r == "" then return nil end
  return r
end

-- is name defined as a function?  getType first; if getType gives no answer
-- at all, the symbol table is searched (var.list, guide p.49)
function MS.isFunc(name)
  local t = MS.typeOf(name)
  if t ~= nil then return t == "FUNC" end
  if type(var) == "table" and type(var.list) == "function" then
    local ok, list = pcall(var.list)
    if ok and type(list) == "table" then
      local low = name:lower()
      for i = 1, #list do
        if tostring(list[i]):lower() == low then return true end
      end
    end
  end
  return false
end

-- numeric value of an expression; returns value, errorNumber, text
--   1. math.evalStr(expr): evaluated with the document settings, like the
--      guided mode and the Calculator page do (exact results in Auto mode);
--      a plain number is read from the text
--   2. an exact result ("25*pi", "5/4"): approx(<result text>), so that the
--      value checked is the one the exact path produced
--   3. approx(expr), then math.eval(expr): math.eval always calculates in
--      approximate mode (guide p.35), so it is only the last fallback
function MS.number(expr)
  local s, e = MS.evalStr(expr)
  if type(s) == "string" then
    local x = P.number(s)
    if x then return x, nil, s end
    local pv = P.parse(s)
    if pv.kind ~= "expr" then return nil, nil, s end         -- a text, list or matrix: no single number
    -- the minus sign of the result text is sent back as the keyboard minus
    local s2 = MS.evalStr("approx(" .. pv.text:gsub(MINUS, "-") .. ")")
    x = (type(s2) == "string") and P.number(s2) or nil
    if x then return x, nil, s end
    s2 = MS.evalStr("approx(" .. expr .. ")")
    x = (type(s2) == "string") and P.number(s2) or nil
    if x then return x, nil, s end
  end
  local r, e2 = MS.eval(expr)
  if type(r) == "number" then return r, nil, s end
  if type(r) == "string" then
    local x = P.number(P.unquote(U.trim(r)))
    if x then return x, nil, s end
  end
  if type(s) == "string" then return nil, nil, s end
  local err = e
  if type(err) ~= "number" and type(e2) == "number" then err = e2 end
  if err == nil then err = e2 end
  return nil, err, nil
end

-- German text for a math server error (number or other value)
function MS.errText(e)
  local n = tonumber(e)
  if n then
    local m = ERR[n]
    if m then return string.format(TXT.errFmt, n, m) end
    return string.format(TXT.errUnknown, n)
  end
  if e == nil then return TXT.errNoResult end
  return TXT.errGeneric .. " (" .. tostring(e) .. ")"
end

-- ----------------------------------------------------------------------------
-- 5. Work queue: all math-server work is done in small pieces from on.timer
-- ----------------------------------------------------------------------------
--   Q.since  time when the last tick ended (or the timer was started)
--   Q.kick   time of the last timer.start call
--   Q.keys   key presses since the last tick, Q.stale  events since the last tick
--   Q.dead   no tick arrives: the work is done in key events (last resort)
local Q = { items = {}, head = 1, tail = 0, timerOn = false, inTick = false, stale = 0, keys = 0,
            since = nil, kick = nil, dead = false }

local function now()
  -- guide p.46: internal millisecond counter
  local ok, t = pcall(timer.getMilliSecCounter)
  if ok and type(t) == "number" then return t end
  return nil
end

function Q.pending()
  return Q.items[Q.head] ~= nil
end

-- job() returns true ("call me again"), "wait" (again, but after the next
-- paint) or anything else (done)
function Q.push(job)
  Q.tail = Q.tail + 1
  Q.items[Q.tail] = job
end

function Q.clear()
  Q.items, Q.head, Q.tail = {}, 1, 0
end

function Q.start()
  -- guide p.46: timer.start must not be called while on.timer is running
  -- (the timer is running then anyway)
  if Q.inTick then return end
  if not Q.timerOn then
    local ok = pcall(timer.start, TICK)
    Q.timerOn = ok and true or false
    Q.stale, Q.keys = 0, 0
    Q.since = now()
    Q.kick = Q.since
  end
end

-- called after every event: keeps the timer alive while work is waiting.
--   * timer not running -> start it
--   * no tick for RESTART_MS -> call timer.start again, the timer may have
--     been lost.  At most once per RESTART_MS: a running timer is reset to
--     the new period by timer.start (guide p.46), so fast events must not
--     postpone the tick.  Without a clock: every 8th event.
--   * key events only: no tick for DEAD_TIMER_MS after the END of the last
--     tick and DEAD_KEYS key presses -> last resort, the work is done right
--     here, about DEAD_WORK_MS per key press (the guide forbids math.eval only
--     during initialisation and in on.restore; on.paint never gets here with
--     fromKey).  Without a clock: after 12 key presses.  The progress pages
--     then ask the user to keep pressing enter (Q.state).
function Q.ensure(fromKey)
  if not Q.pending() or Q.inTick then return end
  if not Q.timerOn then
    Q.start()
    return
  end
  Q.stale = Q.stale + 1
  if fromKey then Q.keys = Q.keys + 1 end
  local t = now()
  local idle = nil
  if t and Q.since and t >= Q.since then idle = t - Q.since end
  if Q.dead then
    -- a timer that was started a moment ago gets the chance to tick first
    -- (a tick ends this mode, see on.timer)
    if fromKey and (not t or not Q.kick or t < Q.kick or t - Q.kick >= DEAD_GRACE_MS) then
      Q.work(DEAD_WORK_MS)
    end
    return
  end
  if idle then
    if idle >= RESTART_MS and t - (Q.kick or Q.since) >= RESTART_MS then
      pcall(timer.start, TICK)
      Q.kick = t
    end
  elseif Q.stale % 8 == 0 then
    pcall(timer.start, TICK)
  end
  if not fromKey then return end
  if (idle and idle >= DEAD_TIMER_MS and Q.keys >= DEAD_KEYS) or (not idle and Q.keys >= 12) then
    Q.dead = true                -- stays in this mode until a real tick arrives
    Q.work(DEAD_WORK_MS)
  end
end

-- runs queue jobs for about budget milliseconds (at most limit jobs)
function Q.run(budget, limit)
  Q.inTick = true
  MS.inTimer = true
  local t0 = now()
  local n = 0
  while Q.pending() do
    local job = Q.items[Q.head]
    local ok, res = pcall(job)
    if not ok then
      MS.inTimer = false
      Q.clear()
      App.fail("timer", res)
      break
    end
    if res == "wait" then break end
    if res ~= true and Q.items[Q.head] == job then
      Q.items[Q.head] = nil
      Q.head = Q.head + 1
    end
    n = n + 1
    if n >= limit then break end
    local t1 = now()
    if not t0 or not t1 then
      if n >= 3 then break end
    elseif t1 < t0 or t1 - t0 >= budget then
      break
    end
  end
  MS.inTimer = false
  Q.inTick = false
  if not Q.pending() then
    Q.clear()
    pcall(timer.stop)       -- guide p.46
    Q.timerOn = false
  end
end

-- "dead" in the last-resort mode; "stuck" when no tick has arrived for
-- DEAD_TIMER_MS although work is waiting (the next key press starts the
-- last-resort mode); else nil.  Used by the progress pages for their text.
function Q.state()
  if Q.dead then return "dead" end
  if Q.pending() and Q.timerOn and Q.keys >= 1 then
    local t = now()
    if t and Q.since and t - Q.since >= DEAD_TIMER_MS then return "stuck" end
  end
  return nil
end

-- last resort (no timer): work done inside a key event
function Q.work(budget)
  Q.run(budget, 400)
  -- the watchdog keeps measuring from the last real tick: Q.since is not touched
end

function Q.tick()
  Q.stale, Q.keys = 0, 0
  Q.run(BUDGET_MS, MAX_PER_TICK)
  -- measured from the END of the tick: a slow tick (probe, a long solve) and
  -- the key presses that queued up meanwhile are not mistaken for a dead timer
  Q.since = now()
end

-- ----------------------------------------------------------------------------
-- 6. Installer
-- ----------------------------------------------------------------------------
-- text of one "Define" command
--   variant 1 (A): Define LibPub head=Func CR: (c)help CR: stmt CR: ... EndFunc
--   variant 2 (B): Define LibPub head=Func:stmt:...:EndFunc     (no comment)
--   variant 3 (C): Define head=Func CR: stmt CR: ... EndFunc      (no comment)
--   variant 4 (D): Define head=Func:stmt:...:EndFunc
--   form "list": label tables are returned as flat lists (lines from def.alt)
function Inst.build(def, v, form)
  local parts = {}
  parts[1] = "Define " .. ((v <= 2) and "LibPub " or "") .. def.head .. "=Func"
  if v == 1 and type(def.cmt) == "string" and def.cmt ~= "" then
    parts[#parts + 1] = def.cmt
  end
  local lines = def.lines or {}
  local alt = (form == "list") and def.alt or nil
  for i = 1, #lines do
    parts[#parts + 1] = (alt and alt[i]) or lines[i]
  end
  parts[#parts + 1] = "EndFunc"
  if v == 1 or v == 3 then
    return table.concat(parts, CR .. ":")
  end
  return table.concat(parts, ":")
end

-- defines one function, trying the variants in order; returns ok, errText
function Inst.defineOne(def)
  local I = S.inst
  local order = {}
  if I.variant then order[1] = I.variant end
  for v = 1, 4 do
    if v ~= I.variant then order[#order + 1] = v end
  end
  local errs = {}
  for k = 1, #order do
    local v = order[k]
    MS.eval("DelVar " .. def.name)           -- remove an older version first
    local _, e = MS.eval(Inst.build(def, v, I.form))
    -- the return value of a successful Define is undocumented: check the type
    if MS.isFunc(def.name) then
      I.counts[v] = (I.counts[v] or 0) + 1
      if not I.variant or v == I.variant then
        I.variant, I.altV, I.altN = v, nil, 0
      elseif I.altV == v then
        -- the preferred variant failed and this one worked three times in a
        -- row: try this one first from now on
        I.altN = (I.altN or 0) + 1
        if I.altN >= 3 then I.variant, I.altV, I.altN = v, nil, 0 end
      else
        I.altV, I.altN = v, 1
      end
      return true
    end
    local code = "?"
    if type(e) == "number" then code = string.format("%d", e) end
    errs[#errs + 1] = VARIANT_LETTER[v] .. code
  end
  return false, table.concat(errs, " ")
end

-- which table form does the device accept?  (strings inside a matrix literal)
function Inst.probeForm()
  local I = S.inst
  I.formNote = nil
  local r = MS.evalStr('["a",1;"b",2]')
  if type(r) == "string" and U.trim(r) ~= "" then
    I.form = "matrix"
    local tab = P.asTable(P.parse(r), 2, true)
    if not (tab and #tab.rows == 2 and tab.cols == 2) then I.formNote = U.sub(r, 1, 40) end
    return
  end
  r = MS.evalStr('{"a",1,"b",2}')
  if type(r) == "string" and U.trim(r) ~= "" then
    I.form = "list"
    local tab = P.asTable(P.parse(r), 2, true)
    if not (tab and #tab.rows == 2) then I.formNote = U.sub(r, 1, 40) end
    return
  end
  I.form = "matrix"       -- neither probe answered: keep the canonical form
  I.formNote = "?"
end

-- finds the first variant that defines a WORKING function (define + call)
function Inst.probeVariant()
  local I = S.inst
  local probe = {
    name = PROBE_NAME, head = PROBE_NAME .. "(zza)", cmt = CMT .. PROBE_NAME .. "(a): Test",
    lines = { "Local zzb", "zzb:=zza+1", "Return zzb" },
  }
  for v = 1, 4 do
    MS.eval("DelVar " .. PROBE_NAME)
    MS.eval(Inst.build(probe, v, "matrix"))
    if MS.isFunc(PROBE_NAME) and MS.number(PROBE_NAME .. "(41)") == 42 then
      I.variant = v
      break
    end
  end
  MS.eval("DelVar " .. PROBE_NAME)
end

local defIndex = nil
function Inst.hasDef(name)
  if not defIndex then
    defIndex = {}
    for i = 1, #DATA.defs do defIndex[DATA.defs[i].name] = i end
  end
  return defIndex[name] ~= nil
end

-- quick check on start: is the library present and current?  known = set of
-- the names that could not be defined last time (from the saved state): they
-- are not expected to be there, so a function this device rejects does not
-- start a complete installation at every opening of the document
function Inst.present(known)
  local defs = DATA.defs
  local n = #defs
  if n == 0 then return false end
  known = known or {}
  if Inst.hasDef("ueber") and not known["ueber"] then
    local r = MS.evalStr("ueber()")
    if type(r) ~= "string" then r = MS.eval("ueber()") end
    if type(r) ~= "string" or P.unquote(U.trim(r)) ~= DATA.version then return false end
  end
  local idx = {}
  for i = 1, n do
    if not known[defs[i].name] then idx[#idx + 1] = i end
  end
  local m = #idx
  if m == 0 then return false end
  local seen = {}
  local picks = { 1, m, math.floor((m + 1) / 2), math.floor((m + 3) / 4), math.floor((3 * m + 1) / 4) }
  for k = 1, #picks do
    local p = picks[k]
    if p >= 1 and p <= m and not seen[p] then
      seen[p] = true
      if not MS.isFunc(defs[idx[p]].name) then return false end
    end
  end
  return true
end

-- I.st[i] = true when definition i is known to be defined, I.err[i] = error
-- text of its last failed attempt.  The counters and the failure list are
-- derived from them, so a cancelled re-installation does not "forget" the
-- functions that are still there.
function Inst.tally()
  local I = S.inst
  local n = #DATA.defs
  local ok, fails = 0, {}
  for i = 1, n do
    if I.st[i] then
      ok = ok + 1
    elseif I.err[i] then
      fails[#fails + 1] = { name = DATA.defs[i].name, err = I.err[i] }
    end
  end
  I.n, I.ok, I.fails = n, ok, fails
  I.present = (n > 0 and ok == n)
end

-- everything is installed except the names in failed (name -> error text)
function Inst.assume(failed)
  local I = S.inst
  I.st, I.err = {}, {}
  for i = 1, #DATA.defs do
    local e = failed and failed[DATA.defs[i].name]
    if e == nil then
      I.st[i] = true
    else
      I.st[i] = false
      I.err[i] = tostring(e)
    end
  end
  Inst.tally()
end

-- LibPub is verified, not assumed: getVarInfo() lists the variables of the
-- problem as rows [name, type, library access, locked] (the reference guide,
-- "getVarInfo()").  Counted are our functions whose third column starts with
-- "LibPub".  Result: I.lib = { pub =, of = } or { note = }
function Inst.libCheck()
  local I = S.inst
  I.lib = nil
  local s, e = MS.evalStr("getVarInfo()")
  if type(s) ~= "string" then
    I.lib = { note = (type(e) == "number") and string.format("Fehler %d", e) or "keine Antwort" }
    return
  end
  local pv = P.parse(s)
  if pv.kind ~= "matrix" or #pv.rows == 0 then
    I.lib = { note = U.sub(P.unquote(U.trim(s)), 1, 24) }
    return
  end
  local mine = {}
  for i = 1, #DATA.defs do
    if I.st[i] then mine[DATA.defs[i].name:lower()] = true end
  end
  local pub, named, funcPub = 0, 0, 0
  for r = 1, #pv.rows do
    local row = pv.rows[r]
    local name = row[1] and U.trim(row[1].text):lower() or ""
    local access = row[3] and row[3].text or ""
    local isPub = (access:sub(1, 6) == "LibPub")
    if mine[name] then
      mine[name] = nil
      named = named + 1
      if isPub then pub = pub + 1 end
    elseif isPub and row[2] and row[2].text == "FUNC" then
      funcPub = funcPub + 1
    end
  end
  -- names not readable in the first column: count the public functions
  if named == 0 and funcPub > 0 then pub = math.min(funcPub, I.ok) end
  I.lib = { pub = pub, of = I.ok }
end

-- true when the installed functions are known NOT to be public library
-- objects (variant C / D, or getVarInfo() does not say "LibPub"): they work in
-- this document only
function Inst.noLibrary()
  local I = S.inst
  if I.phase ~= "done" or (I.ok or 0) == 0 then return false end
  if I.variant and I.variant >= 3 then return true end
  local L = I.lib
  return type(L) == "table" and L.pub ~= nil and L.pub < (L.of or 0)
end

-- resume = true: only what is missing is installed (after a cancel)
function Inst.begin(auto, resume)
  local I = S.inst
  local n = #DATA.defs
  if type(I.st) ~= "table" or type(I.err) ~= "table" then I.st, I.err = {}, {} end
  I.resume = (resume and I.cancelled) and true or false
  if not I.resume then I.counts = { 0, 0, 0, 0 } end
  I.phase, I.i, I.n, I.ok = "probe", 0, n, 0
  I.fails, I.runFails, I.changed = {}, 0, false
  I.variant, I.form, I.formNote, I.lib = nil, nil, nil, nil
  I.altV, I.altN = nil, 0
  I.present, I.cancel, I.cancelled, I.auto = false, false, false, auto and true or false
  S.test.phase = "idle"
  S.prog = { mode = "install" }
  S.screen = "install"
  Q.push(Inst.step)
  Q.start()
end

-- queue job: one small step of the installation per call
function Inst.step()
  local I = S.inst
  if I.cancel then
    Inst.finish(true)
    return false
  end
  if I.phase == "probe" then
    Inst.probeForm()
    Inst.probeVariant()
    I.phase = "defs"
    return true
  end
  if I.phase == "defs" then
    repeat
      if I.i >= I.n then
        Inst.finish(false)
        return false
      end
      I.i = I.i + 1
    until not (I.resume and I.st[I.i])
    local def = DATA.defs[I.i]
    local ok, err = Inst.defineOne(def)
    if ok then
      I.st[I.i], I.err[I.i] = true, nil
      I.changed = true
    else
      I.st[I.i], I.err[I.i] = false, err or "?"
      I.runFails = I.runFails + 1
    end
    return true
  end
  return false
end

function Inst.finish(cancelled)
  local I = S.inst
  I.phase = "done"
  I.cancelled = cancelled and true or false
  Inst.tally()
  if I.changed then
    -- guide p.18: the user is asked to save when the document is closed
    pcall(document.markChanged)
  end
  if I.ok > 0 then Inst.libCheck() end
  Rep.device()
  if not cancelled and AUTO_SELFTEST and #DATA.tests > 0 and I.ok > 0 then
    Test.begin(true)
  else
    S.done.scroll = 0
    S.screen = "done"
  end
end

-- ----------------------------------------------------------------------------
-- 7. Self-test
-- ----------------------------------------------------------------------------
function Test.begin(auto)
  local X = S.test
  X.phase, X.i, X.n, X.ok = "run", 0, #DATA.tests, 0
  X.fails, X.cancel, X.cancelled, X.auto = {}, false, false, auto and true or false
  X.more, X.nfails, X.xset = {}, 0, false
  S.prog = { mode = "test" }
  S.screen = "install"
  Q.push(Test.step)
  Q.start()
end

local function shortText(s, n)
  s = tostring(s)
  if U.len(s) > n then return U.sub(s, 1, n) .. ELL end
  return s
end

-- value of row r, column k of a label table call, in either table form
local function tableCell(t)
  local K = tonumber(t.K) or 2
  local r, k = tonumber(t.r) or 1, tonumber(t.k) or 2
  local exprM = t.c .. "[" .. r .. "," .. k .. "]"
  local exprL = t.c .. "[" .. ((r - 1) * K + k) .. "]"
  local first, second = exprM, exprL
  if S.inst.form == "list" then first, second = exprL, exprM end
  local val, err, text = MS.number(first)
  if val ~= nil then return val, nil, text, first end
  local val2, _, text2 = MS.number(second)
  if val2 ~= nil then return val2, nil, text2, second end
  -- last resort: read the whole table (document settings first, like the
  -- guided mode) and pick the cell in Lua
  local s = MS.evalStr(t.c)
  if type(s) ~= "string" then s = MS.evalStr("approx(" .. t.c .. ")") end
  if type(s) == "string" then
    local pv = P.parse(s)
    if pv.kind == "str" then return nil, err, pv.text, first end
    local tab = P.asTable(pv, K, true)
    local cell = tab and tab.rows[r] and tab.rows[r][k]
    if cell then
      local x = P.number(cell.text)
      if not x and not cell.str then
        -- an exact value: its decimal value, else the cell of approx(call)
        local s2 = MS.evalStr("approx(" .. cell.text:gsub(MINUS, "-") .. ")")
        x = (type(s2) == "string") and P.number(s2) or nil
        if not x then
          s2 = MS.evalStr("approx(" .. t.c .. ")")
          local ta = (type(s2) == "string") and P.asTable(P.parse(s2), K, true) or nil
          local ca = ta and ta.rows[r] and ta.rows[r][k]
          x = ca and P.number(ca.text) or nil
        end
      end
      if x then return x, nil, cell.text, first end
      return nil, err, cell.text, first
    end
    return nil, err, text or s, first
  end
  return nil, err, text, first
end

-- runs one test; returns true or false, failure record
function Test.runOne(t)
  local name = tostring(t.f or "?")
  if t.s ~= nil or t.p ~= nil then
    local expr = t.e or t.c or ""
    local s, e = MS.evalStr(expr)
    local err
    if type(s) ~= "string" then
      local r2, e2 = MS.eval(expr)
      if type(r2) == "string" then s = r2 else err = e or e2 end
    end
    local got, want
    if type(s) == "string" then
      got = P.unquote(U.trim(s))
      if t.s ~= nil then
        if got == t.s then return true end
        want = tostring(t.s)
      else
        if got:sub(1, #t.p) == t.p then return true end
        want = tostring(t.p) .. ELL
      end
    else
      want = tostring(t.s or t.p)
    end
    return false, { f = name, x = expr, want = shortText(want, 40), got = got and shortText(got, 40) or nil, err = err }
  end
  local val, err, text, expr
  if t.c then
    val, err, text, expr = tableCell(t)
  else
    expr = t.e or ""
    val, err, text = MS.number(expr)
  end
  if val ~= nil and val == val and type(t.v) == "number" then
    local lim = tonumber(t.t) or 1e-6
    if (t.rel or t.t == nil) and t.v ~= 0 then lim = lim * math.abs(t.v) end
    -- results read from text have about 12 significant digits
    lim = math.max(lim, 1e-11 * math.abs(t.v))
    if math.abs(val - t.v) <= lim then return true end
  end
  local got
  if val ~= nil then got = P.fmtNum(val, 12) elseif text then got = shortText(text, 40) end
  return false, { f = name, x = expr, want = P.fmtNum(t.v, 12), got = got, err = err }
end

-- queue job: one test per call
function Test.step()
  local X = S.test
  if X.cancel then
    Test.finish(true)
    return false
  end
  if X.i == 0 then
    if S.inst.form == nil then
      Inst.probeForm()        -- library was already installed: find the table form
    end
    if S.inst.lib == nil and type(S.inst.st) == "table" and S.inst.ok > 0 then
      Inst.libCheck()         -- ... and whether its functions are public library objects
    end
    -- many tests pass x as the unknown: a value of x makes them fail
    local tx = MS.typeOf("x")
    X.xset = (tx ~= nil and tx ~= "NONE")
  end
  if X.i >= X.n then
    Test.finish(false)
    return false
  end
  X.i = X.i + 1
  local ok, fail = Test.runOne(DATA.tests[X.i])
  if ok then
    X.ok = X.ok + 1
  else
    X.fails[#X.fails + 1] = fail
  end
  return true
end

-- keeps at most MAX_SAVED failures with all details (two per function, so
-- that many functions get a detailed entry) and the names of all the other
-- functions that failed
function Test.digest()
  local X = S.test
  local all = X.fails
  local shown, more, per, named, listed = {}, {}, {}, {}, {}
  for i = 1, #all do
    local name = tostring(all[i].f)
    per[name] = (per[name] or 0) + 1
    if #shown < MAX_SAVED and per[name] <= 2 then
      shown[#shown + 1] = all[i]
      named[name] = true
    end
  end
  for i = 1, #all do
    local name = tostring(all[i].f)
    if not named[name] and not listed[name] then
      listed[name] = true
      more[#more + 1] = name
    end
  end
  X.nfails, X.fails, X.more = #all, shown, more
end

function Test.finish(cancelled)
  local X = S.test
  X.phase = "done"
  X.cancelled = cancelled and true or false
  Test.digest()
  Rep.device()
  if X.auto then
    S.done.scroll = 0
    S.screen = "done"
  else
    Rep.open("tools")
  end
end

function Test.summary()
  local X = S.test
  if X.phase ~= "done" then
    if #DATA.tests == 0 then return TXT.testNoTests, "dim" end
    return TXT.testNever, "dim"
  end
  if X.cancelled then
    return string.format(TXT.testCancel, X.i, X.n, X.ok), "warn"
  end
  return string.format(TXT.testSum, X.ok, X.n), (X.ok == X.n) and "ok" or "bad"
end

-- ----------------------------------------------------------------------------
-- 8. Report (installation + self-test + device), kept in the saved state
-- ----------------------------------------------------------------------------
local SEP = " " .. DOT .. " "

-- collects the device information (timer context: uses the math server)
function Rep.device()
  local parts = {}
  local ok, hw = pcall(platform.hw)                 -- guide p.40
  if ok and hw ~= nil then parts[#parts + 1] = "hw " .. tostring(hw) end
  parts[#parts + 1] = "API " .. tostring(platform.apilevel)
  if MS.inTimer then
    -- "DrawLine" exists on second-generation handhelds only: there the math
    -- server answers 930
    local _, e = MS.eval("DrawLine")
    parts[#parts + 1] = (e == 930) and "Gen. 2" or "Gen. 1"
  end
  S.devShort = table.concat(parts, SEP)             -- for the "Info" line of the finished page
  parts[#parts + 1] = "Daten " .. tostring(DATA.version)
  parts[#parts + 1] = tostring(S.W) .. "x" .. tostring(S.H)
  S.dev = table.concat(parts, SEP)
end

local function formName(form)
  if form == "matrix" then return TXT.formMatrix end
  if form == "list" then return TXT.formList end
  return TXT.formUnknown
end

-- "... und 12 weitere: name, name, ..." for the failures without a detailed entry
local function moreLine(count, names)
  local t = string.format(TXT.repMore, count)
  if type(names) == "table" and #names > 0 then
    return t .. ": " .. table.concat(names, ", ")
  end
  return t
end

-- source lines of the report: { t = text, c = colour key, f = font key }
--   1. the summary line (self-test)   2. installation, variant, table
--   form, LibPub, device (short, always on the first page)   3. failures
function Rep.lines()
  local out = {}
  local function add(t, c, f) out[#out + 1] = { t = t, c = c, f = f } end
  local I, X = S.inst, S.test
  local sum, col = Test.summary()
  add(sum, col, "bold")
  if X.phase == "done" and X.xset then add(TXT.repXset, "warn") end
  if I.n > 0 then
    add(string.format(TXT.repInstSum, I.ok, I.n), (I.ok == I.n) and "ok" or "bad")
  end
  if I.cancelled then add(TXT.repInstCancel, "warn") end
  if I.variant then
    local v = I.variant
    local extra = ""
    for k = 1, 4 do
      if k ~= v and (I.counts[k] or 0) > 0 then
        extra = extra .. ", " .. VARIANT_LETTER[k] .. ": " .. I.counts[k]
      end
    end
    add(string.format(TXT.repVariant, VARIANT_LETTER[v], VARIANT_TEXT[v]) .. extra, "fg")
    if v >= 3 then add(TXT.repNoLib, "warn") end
  else
    add(TXT.repVarNone, "dim")
  end
  add(string.format(TXT.repForm, formName(I.form)), "fg")
  if I.formNote then add(string.format(TXT.repFormNote, tostring(I.formNote)), "warn") end
  local L = I.lib
  if type(L) == "table" then
    if L.pub then
      local full = (L.pub >= (L.of or 0))
      add(string.format(TXT.repLib, L.pub, L.of or 0), full and "fg" or "warn")
      if not full and (I.variant or 1) <= 2 then add(TXT.repLibWarn, "warn") end
    else
      add(string.format(TXT.repLibNone, tostring(L.note or "?")), "dim")
    end
  end
  add(string.format(TXT.repDev, S.dev or ("Daten " .. tostring(DATA.version))), "fg")
  local nTest = (X.phase == "done") and (X.nfails or #X.fails) or 0
  if nTest > 0 then
    add("", nil)
    add(TXT.repFailTest, "accent", "smallb")
    for i = 1, #X.fails do
      local f = X.fails[i]
      if f.got ~= nil then
        add(string.format(TXT.repFailVal, tostring(f.f), tostring(f.want), tostring(f.got)), "bad")
      else
        local code = (type(f.err) == "number") and string.format("%d", f.err) or tostring(f.err or "?")
        add(string.format(TXT.repFailErr, tostring(f.f), code), "bad")
      end
      if f.x then add("   " .. tostring(f.x), "dim") end
    end
    if nTest > #X.fails then add(moreLine(nTest - #X.fails, X.more), "bad") end
  end
  if #I.fails > 0 then
    add("", nil)
    add(TXT.repFailInstH, "accent", "smallb")
    add(TXT.repLegend, "dim")
    local shown = math.min(#I.fails, MAX_SAVED)
    for i = 1, shown do
      add(string.format(TXT.repFailInst, tostring(I.fails[i].name), tostring(I.fails[i].err)), "bad")
    end
    if #I.fails > shown then
      local names = {}
      for i = shown + 1, #I.fails do names[#names + 1] = tostring(I.fails[i].name) end
      add(moreLine(#I.fails - shown, names), "bad")
    end
  end
  add("", nil)
  if nTest > 0 or #I.fails > 0 then add(TXT.repTell, "dim") end
  add(TXT.repTellCopy, "dim")
  if ASCII_UI then add(string.format(TXT.repGlyphs, GLYPHS), "dim") end
  return out
end

function Rep.open(back)
  S.rep = { src = Rep.lines(), scroll = 0, max = 0, back = back or "tools" }
  S.screen = "report"
end

function Rep.text()
  local t = {}
  local src = Rep.lines()
  for i = 1, #src do t[i] = src[i].t end
  return table.concat(t, "\n")
end

-- ----------------------------------------------------------------------------
-- 9. Guided mode: menu, lists, search, form, evaluation, result views
-- ----------------------------------------------------------------------------
local menuCache = nil

function Guide.menu()
  if menuCache then return menuCache end
  local items = {
    { kind = "search", text = TXT.mSearch },
    { kind = "tools", text = TXT.mTools },
    { kind = "help", text = TXT.mHelp },
  }
  local byGroup, known = {}, {}
  for i = 1, #DATA.funcs do
    local g = DATA.funcs[i].group or 0
    if not byGroup[g] then byGroup[g] = {} end
    local t = byGroup[g]
    t[#t + 1] = i
  end
  for k = 1, #DATA.groups do
    local g = DATA.groups[k]
    known[g.id] = true
    if byGroup[g.id] then
      items[#items + 1] = { kind = "group", id = g.id, text = tostring(g.title or g.id), funcs = byGroup[g.id] }
    end
  end
  local rest = {}
  for i = 1, #DATA.funcs do
    if not known[DATA.funcs[i].group or 0] then rest[#rest + 1] = i end
  end
  if #rest > 0 then
    items[#items + 1] = { kind = "group", id = -1, text = TXT.mOther, funcs = rest }
  end
  menuCache = items
  return items
end

function Guide.funcIndex(name)
  for i = 1, #DATA.funcs do
    if DATA.funcs[i].name == name then return i end
  end
  return nil
end

function Guide.openGroup(item)
  local items = {}
  for i = 1, #item.funcs do items[i] = item.funcs[i] end
  S.list = { title = item.text, items = items, sel = 1, top = 1, search = false, filter = "", group = item.id }
  S.screen = "list"
end

-- fills S.list.items from the filter text (name matches first)
function Guide.refilter()
  local L = S.list
  local key = U.fold(U.trim(L.filter or ""))
  local scored = {}
  for i = 1, #DATA.funcs do
    local f = DATA.funcs[i]
    local name = tostring(f.name or "")
    local score
    if key == "" then
      score = 1
    else
      if not f._nm then f._nm = U.fold(name) end
      local nm = f._nm
      if nm:sub(1, #key) == key then
        score = 1
      elseif nm:find(key, 1, true) then
        score = 2
      else
        if not f._key then f._key = U.fold((f.kurz or "") .. " " .. (f.syntax or "")) end
        if f._key:find(key, 1, true) then score = 3 end
      end
    end
    if score then scored[#scored + 1] = { i = i, s = score, n = name } end
  end
  table.sort(scored, function(a, b)
    if a.s ~= b.s then return a.s < b.s end
    if a.n ~= b.n then return a.n < b.n end
    return a.i < b.i
  end)
  local items = {}
  for k = 1, #scored do items[k] = scored[k].i end
  L.items, L.sel, L.top, L.nameW = items, 1, 1, nil
end

function Guide.openSearch(filter)
  S.list = { title = TXT.searchTitle, items = {}, sel = 1, top = 1, search = true, filter = filter or "" }
  Guide.refilter()
  S.screen = "list"
end

-- text input fields ------------------------------------------------------------
-- f.sel = true: the whole text is "selected" (drawn highlighted).  The first
-- character typed then replaces it - a pre-filled example value is not
-- extended by accident (2000 -> 20005000).  Arrow keys and del switch to
-- normal editing and keep the text.
local function newField(text)
  local ch = {}
  local all = U.chars(tostring(text or ""))
  for i = 1, #all do
    if U.typeable(all[i]) and #ch < MAX_INPUT then ch[#ch + 1] = all[i] end
  end
  return { ch = ch, caret = #ch, off = 0, sel = (#ch > 0) }
end

local function fieldText(f)
  return table.concat(f.ch)
end

local function fieldSelect(f)
  if f then
    f.caret = #f.ch
    f.sel = (#f.ch > 0)
  end
end

-- inserts the typeable characters of s at the caret; returns their number
local function fieldInsert(f, s)
  local ch = U.chars(s)
  local n = 0
  for i = 1, #ch do
    local c = ch[i]
    if U.typeable(c) then
      if f.sel then
        f.ch, f.caret, f.off, f.sel = {}, 0, 0, false
      end
      if #f.ch >= MAX_INPUT then break end
      table.insert(f.ch, f.caret + 1, c)
      f.caret = f.caret + 1
      n = n + 1
    end
  end
  return n
end

function Guide.saveForm()
  local F = S.form
  if not F then return end
  local vals = {}
  for i = 1, #F.fields do vals[i] = fieldText(F.fields[i]) end
  S.formCache[F.fn.name] = vals
end

function Guide.openForm(fi)
  local fn = DATA.funcs[fi]
  if not fn then return false end
  local params = fn.params or {}
  local cache = S.formCache[fn.name]
  local F = { fi = fi, fn = fn, fields = {}, focus = 1, top = 1, note = nil }
  for i = 1, #params do
    local v = cache and cache[i]
    if v == nil then v = params[i].e or "" end
    F.fields[i] = newField(v)
  end
  S.form = F
  S.screen = "form"
  return true
end

-- the function the user is looking at (list, form, result ...), or nil
function Guide.current()
  local sc = S.screen
  if sc == "list" then
    local fi = S.list.items[S.list.sel]
    return fi and DATA.funcs[fi] or nil
  end
  if sc == "form" then return S.form and S.form.fn or nil end
  if sc == "result" or sc == "xask" then
    local R = S.result or S.xask
    return (R and R.fn) or (S.form and S.form.fn) or nil
  end
  return nil
end

-- source lines of the page "Beschreibung": everything the data say about fn,
-- never shortened
function Guide.infoLines(fn)
  local out = {}
  local function add(t, c, f) out[#out + 1] = { t = t, c = c, f = f } end
  add(dsp(fn.syntax or fn.name), "accent", "bold")
  if fn.kurz and fn.kurz ~= "" then add(dsp(fn.kurz), "fg", "body") end
  if type(fn.hinweis) == "string" and fn.hinweis ~= "" then add(dsp(fn.hinweis), "warn", "body") end
  local params = fn.params or {}
  if #params > 0 then
    add("", nil)
    add(TXT.infoParams, "accent", "smallb")
    for i = 1, #params do
      local p = params[i]
      local t = string.format(TXT.infoParam, dsp(p.n or i), dsp(p.d or ""))
      if p.e and p.e ~= "" then t = t .. string.format(TXT.infoEg, tostring(p.e)) end
      add(t, "fg")
    end
    add(TXT.infoDec, "dim")
  end
  if fn.example and fn.example ~= "" then
    add("", nil)
    add(TXT.infoExample, "accent", "smallb")
    add(string.format(TXT.infoCalc, tostring(fn.example)), "fg")
  end
  return out
end

-- opens the description of the current function; false when there is none
function Guide.openInfo()
  local fn = Guide.current()
  if not fn then return false end
  S.info = { fn = fn, src = Guide.infoLines(fn), scroll = 0, max = 0, back = S.screen }
  S.screen = "info"
  return true
end

-- name(arg1,arg2,...) from the fields; empty fields show as "?" when display
function Guide.compose(F, display)
  local args = {}
  for i = 1, #F.fields do
    local t = U.trim(fieldText(F.fields[i]))
    if t == "" and display then t = "?" end
    args[i] = t
  end
  return tostring(F.fn.name) .. "(" .. table.concat(args, ",") .. ")"
end

-- returns index and message of the first field that cannot be used
function Guide.validate(F)
  local params = F.fn.params or {}
  for i = 1, #F.fields do
    local t = U.trim(fieldText(F.fields[i]))
    local pn = tostring(params[i] and params[i].n or i)
    if t == "" then return i, string.format(TXT.errEmpty, pn) end
    if #P.split(t, ",") > 1 then
      -- a comma outside brackets: a decimal comma, or a list without braces
      local eg = U.trim(tostring(params[i] and params[i].e or "")):sub(1, 1)
      if eg == "{" then return i, string.format(TXT.errList, pn) end
      if eg == "[" then return i, string.format(TXT.errMatrix, pn) end
      return i, string.format(TXT.errComma, pn)
    end
  end
  return nil
end

local function textColor(text)
  if text:sub(1, 6) == "Fehler" or text:sub(1, 6) == "FALSCH" then return C.bad end
  if text:sub(1, 7) == "RICHTIG" then return C.ok end
  if text:sub(1, 6) == "UNKLAR" then return C.warn end
  return C.fg
end

-- decimal text to show next to an exact value, or nil when it adds nothing
local function approxFor(exact, approx)
  if type(approx) ~= "string" or approx == "" or approx == exact then return nil end
  if not P.numeric(approx) then return nil end
  if P.number(exact) then return nil end        -- exact is a plain number already
  return P.shorten(approx)
end

local function cellText(cell)
  if not cell then return "" end
  if cell.str then return cell.text end
  return P.shorten(cell.text)
end

-- turns the result strings into a view description for the painter
--   kind "text"  : text, color
--   kind "value" : exact, approx
--   kind "table" : rows { label, exact, approx, color }
--   kind "grid"  : titles, rows (texts), rowsA (decimal texts), labelCol
function Guide.buildView(fn, exact, approx)
  local pv = P.parse(exact)
  local pa = (type(approx) == "string") and P.parse(approx) or nil
  fn = fn or {}
  if pv.kind == "none" then
    return { kind = "text", text = TXT.errNoResult, color = C.bad }
  end
  if pv.kind == "str" then
    if U.trim(pv.text) == "" then
      return { kind = "text", text = TXT.resEmptyStr, color = C.dim }
    end
    return { kind = "text", text = pv.text, color = textColor(pv.text) }
  end
  if pv.kind == "expr" then
    local bare = pv.text:gsub("[ \t]", "")
    local nm = tostring(fn.name or "")
    if nm ~= "" and bare:sub(1, #nm + 1):lower() == nm .. "(" and P.closing(bare, #nm + 1) == #bare then
      -- the math server returned the call unevaluated: function is missing
      return { kind = "text", text = string.format(TXT.notInstalled, nm), color = C.bad, missing = true }
    end
    local ap = pa and (pa.kind == "expr") and approxFor(pv.text, pa.text) or nil
    return { kind = "value", exact = P.shorten(pv.text), approx = ap }
  end
  local hinted = (fn.ret == "table")
  local tab = P.asTable(pv, fn.K, hinted)
  if tab then
    local tabA = pa and P.asTable(pa, fn.K, hinted) or nil
    if tabA and (#tabA.rows ~= #tab.rows or tabA.cols ~= tab.cols) then tabA = nil end
    if tab.cols == 2 then
      local rows = {}
      for i = 1, #tab.rows do
        local cell = tab.rows[i][2]
        local row = { label = tab.rows[i][1].text, exact = cellText(cell) }
        if cell.str then
          row.color = textColor(cell.text)
        elseif tabA then
          row.approx = approxFor(cell.text, tabA.rows[i][2].text)
        end
        rows[i] = row
      end
      return { kind = "table", rows = rows }
    end
    -- label table with several value columns: grid with a label column
    -- (raw / rawA keep the unrounded texts for a narrower layout)
    local rows, rowsA, raw, rawA, anyA = {}, {}, {}, {}, false
    for i = 1, #tab.rows do
      local r, ra, w, wa = {}, {}, {}, {}
      for c = 1, tab.cols do
        local cell = tab.rows[i][c]
        r[c] = cellText(cell)
        ra[c] = r[c]
        if not cell.str then w[c] = cell.text end
        wa[c] = w[c]
        if c > 1 and tabA then
          local ap = approxFor(cell.text, tabA.rows[i][c].text)
          if ap then ra[c] = ap; wa[c] = tabA.rows[i][c].text; anyA = true end
        end
      end
      rows[i], rowsA[i], raw[i], rawA[i] = r, ra, w, wa
    end
    return { kind = "grid", rows = rows, rowsA = anyA and rowsA or nil, raw = raw, rawA = anyA and rawA or nil,
             labelCol = true, col = 1, dec = false }
  end
  if pv.kind == "matrix" then
    local rows, rowsA, raw, rawA, anyA, cells = {}, {}, {}, {}, false, 0
    local okA = pa and pa.kind == "matrix" and #pa.rows == #pv.rows
    for i = 1, #pv.rows do
      local r, ra, w, wa = {}, {}, {}, {}
      for c = 1, #pv.rows[i] do
        local cell = pv.rows[i][c]
        r[c] = cellText(cell)
        ra[c] = r[c]
        if not cell.str then w[c] = cell.text end
        wa[c] = w[c]
        if cell.str or cell.text ~= "" then cells = cells + 1 end
        local ca = okA and pa.rows[i][c]
        if ca then
          local ap = approxFor(cell.text, ca.text)
          if ap then ra[c] = ap; wa[c] = ca.text; anyA = true end
        end
      end
      rows[i], rowsA[i], raw[i], rawA[i] = r, ra, w, wa
    end
    if cells == 0 then
      -- an empty matrix: show what the calculator answered
      return { kind = "value", exact = pv.text }
    end
    local titles = nil
    if type(fn.spalten) == "table" and #fn.spalten > 0 then titles = fn.spalten end
    return { kind = "grid", rows = rows, rowsA = anyA and rowsA or nil, raw = raw, rawA = anyA and rawA or nil,
             titles = titles, col = 1, dec = false }
  end
  -- plain list: numbered rows
  local rows = {}
  local okA = pa and pa.kind == "list" and #pa.items == #pv.items
  for i = 1, #pv.items do
    local cell = pv.items[i]
    local row = { label = tostring(i), exact = cellText(cell) }
    if cell.str then
      row.color = textColor(cell.text)
    elseif okA then
      row.approx = approxFor(cell.text, pa.items[i].text)
    end
    rows[i] = row
  end
  if #rows == 0 then
    return { kind = "value", exact = "{}" }
  end
  return { kind = "table", rows = rows, numbered = true }
end

-- true if a result text contains something a decimal value could explain
-- (fractions, roots, pi ...); plain numbers and texts need no second call
function Guide.wantsApprox(exact)
  local pv = P.parse(exact)
  local function open(cell)
    return not cell.str and P.number(cell.text) == nil
  end
  if pv.kind == "expr" then return P.number(pv.text) == nil end
  if pv.kind == "list" then
    for i = 1, #pv.items do
      if open(pv.items[i]) then return true end
    end
  elseif pv.kind == "matrix" then
    for i = 1, #pv.rows do
      for k = 1, #pv.rows[i] do
        if open(pv.rows[i][k]) then return true end
      end
    end
  end
  return false
end

-- evaluates R.call (timer context) and fills R.view or R.err
function Guide.evaluate(R)
  local call = R.call
  local r, e = MS.evalStr(call)
  R.busy = false
  if type(r) ~= "string" then
    R.err = MS.errText(e)
    R.errNo = e
    return
  end
  local a = nil
  if Guide.wantsApprox(r) then
    a = MS.evalStr("approx(" .. call .. ")")
    if type(a) ~= "string" then a = nil end
  end
  R.raw = r
  R.view = Guide.buildView(R.fn, r, a)
end

-- queue job factory: waits until "Rechne ..." was painted, then runs body
local function afterPaint(body)
  local f0, tries = S.frames, 0
  return function()
    -- (last resort without timer: no paint can come in between, do not wait)
    if S.frames == f0 and tries < 3 and not Q.dead then
      tries = tries + 1
      return "wait"
    end
    return body()
  end
end

-- starts the evaluation of a call (any context); the work is done in on.timer
function Guide.run(call, fn)
  local R = { call = call, fn = fn, busy = true, scroll = 0, max = 0 }
  S.result = R
  S.screen = "result"
  Q.push(afterPaint(function()
    if S.result ~= R or not R.busy then return false end      -- cancelled
    if P.hasIdent(call, "x") then
      local t = MS.typeOf("x")
      if t and t ~= "NONE" then
        S.xask = { call = call, fn = fn }
        R.busy = false
        S.screen = "xask"
        return false
      end
    end
    Guide.evaluate(R)
    return false
  end))
  Q.start()
end

-- the user agreed to delete x: DelVar x, then evaluate
function Guide.runAfterDelVar()
  local X = S.xask
  if not X then return end
  local R = { call = X.call, fn = X.fn, busy = true, scroll = 0, max = 0 }
  S.result = R
  S.xask = nil
  S.screen = "result"
  Q.push(afterPaint(function()
    if S.result ~= R or not R.busy then return false end
    MS.eval("DelVar x")
    local t = MS.typeOf("x")
    if t and t ~= "NONE" then
      R.busy = false
      R.err = TXT.xStill
      return false
    end
    Guide.evaluate(R)
    return false
  end))
  Q.start()
end

function Guide.submit()
  local F = S.form
  if not F then return end
  local idx, note = Guide.validate(F)
  if idx then
    F.focus = idx
    F.note = note
    F.fields[idx].sel = false            -- the value is to be corrected, not replaced
    return
  end
  F.note = nil
  Guide.saveForm()
  Guide.run(Guide.compose(F, false), F.fn)
end

-- ----------------------------------------------------------------------------
-- 10. Application control: start, navigation, errors, saved state
-- ----------------------------------------------------------------------------
function App.busy()
  return S.screen == "install" or S.screen == "boot"
end

function App.goMenu()
  if App.busy() then return end
  S.screen = "menu"
end

function App.openHelp()
  if App.busy() then return end
  if S.screen ~= "help" then
    S.help = { scroll = 0, max = 0, back = S.screen }
    S.screen = "help"
  end
end

-- ctrl + trig: on a list or a form the description of that function, on every
-- other page the general help
function App.contextHelp()
  if App.busy() then return end
  if (S.screen == "list" or S.screen == "form") and Guide.openInfo() then return end
  App.openHelp()
end

function App.openTools()
  if App.busy() then return end
  S.tools.sel = 1
  S.screen = "tools"
end

-- "Neu installieren" asks first: enter = yes, esc = no
function App.askInstall()
  if App.busy() then return end
  if S.screen ~= "confirm" then
    S.confirm = { back = (S.screen == "tools") and "tools" or "menu" }
    S.screen = "confirm"
  end
end

-- a Lua error was caught: remember it, stop all work, show it
function App.fail(where, err)
  S.err = { where = tostring(where), msg = tostring(err) }
  Q.clear()
  if S.result then S.result.busy = false end
  if S.inst.phase ~= "done" then
    S.inst.phase = "idle"
    if type(S.inst.st) == "table" then pcall(Inst.tally) end      -- what is installed so far
  end
  if S.test.phase == "run" then S.test.phase = "idle" end
end

-- leaves the error page: always back to the main menu, so that a page that
-- cannot be painted does not trap the user
function App.recover()
  S.err = nil
  S.msg = nil
  S.result = nil
  S.xask = nil
  S.screen = "menu"
  S.started = true
end

local function plainNumber(v, lo, hi)
  if type(v) ~= "number" or v ~= v then return nil end
  v = math.floor(v)
  if v < lo or v > hi then return nil end
  return v
end

local function copyFails(src, isTest)
  local out = {}
  if type(src) ~= "table" then return out end
  for i = 1, math.min(#src, MAX_SAVED) do
    local f = src[i]
    if type(f) == "table" then
      if isTest then
        out[#out + 1] = { f = tostring(f.f or "?"), x = f.x and tostring(f.x) or nil,
                          want = f.want and tostring(f.want) or nil, got = f.got and tostring(f.got) or nil,
                          err = (type(f.err) == "number") and f.err or (f.err and tostring(f.err)) or nil }
      else
        out[#out + 1] = { name = tostring(f.name or "?"), err = tostring(f.err or "?") }
      end
    end
  end
  return out
end

-- plain list of names (strings only), at most limit entries
local function copyNames(src, limit)
  local out = {}
  if type(src) ~= "table" then return out end
  for i = 1, math.min(#src, limit) do
    if type(src[i]) == "string" then out[#out + 1] = U.sub(src[i], 1, 40) end
  end
  return out
end

-- what the saved state knows about definitions this device rejects:
-- name -> error text.  nil when the state is missing, belongs to other data,
-- or its installation was cancelled / defined nothing / does not add up.
function App.savedFails()
  local st = S.saved
  if type(st) ~= "table" or st.fmt ~= 1 or st.ver ~= DATA.version then return nil end
  local si = st.inst
  if type(si) ~= "table" or si.cancelled then return nil end
  local n = #DATA.defs
  local okc = plainNumber(si.ok, 1, 100000)
  if not okc or plainNumber(si.n, 0, 100000) ~= n then return nil end
  local known, count = {}, 0
  local function note(name, err)
    if type(name) == "string" and Inst.hasDef(name) and known[name] == nil then
      known[name] = err
      count = count + 1
    end
  end
  if type(si.fails) == "table" then
    for i = 1, #si.fails do
      local f = si.fails[i]
      if type(f) == "table" then note(f.name, tostring(f.err or "?")) end
    end
  end
  if type(si.more) == "table" then
    for i = 1, #si.more do note(si.more[i], "?") end
  end
  if okc + count ~= n then return nil end
  return known
end

-- first timer job: is the library installed and current?
--   * yes (the functions the saved state lists as "could not be defined" are
--     not expected to be there) -> main menu
--   * ueber() missing or of another version, or a function that was installed
--     is gone -> install
function App.startJob()
  S.started = true
  if #DATA.defs == 0 then
    S.screen = "menu"
    return false
  end
  local known = App.savedFails()
  if Inst.present(known) then
    S.inst.phase = "done"
    Inst.assume(known)
    S.screen = "menu"
    pcall(App.applySaved)
  else
    S.saved = nil
    Inst.begin(true)
  end
  return false
end

-- state for on.save: plain data only
function App.saveState()
  local st = { fmt = 1, ver = DATA.version }
  local sc = S.screen
  if sc == "info" then sc = S.info and S.info.back or "menu" end
  if sc == "confirm" then sc = "tools" end
  if sc == "result" or sc == "xask" then sc = "form" end
  if sc ~= "menu" and sc ~= "list" and sc ~= "form" and sc ~= "tools" and sc ~= "report" and sc ~= "help" then
    sc = "menu"
  end
  if sc == "form" and not S.form then sc = "menu" end
  st.screen = sc
  st.menuSel = S.menu.sel
  local L = S.list
  st.list = { search = L.search and true or false, filter = tostring(L.filter or ""), group = L.group, sel = L.sel }
  if S.form then
    Guide.saveForm()
    local vals = {}
    for i = 1, #S.form.fields do vals[i] = fieldText(S.form.fields[i]) end
    st.form = { name = S.form.fn.name, focus = S.form.focus, vals = vals }
  end
  local I, X = S.inst, S.test
  local names = {}
  for i = MAX_SAVED + 1, #I.fails do names[#names + 1] = tostring(I.fails[i].name) end
  st.inst = { ok = I.ok, n = I.n, variant = I.variant, form = I.form, formNote = I.formNote,
              cancelled = (I.cancelled or I.phase ~= "done") and true or false,
              counts = { I.counts[1], I.counts[2], I.counts[3], I.counts[4] },
              fails = copyFails(I.fails, false), more = names, nfails = #I.fails }
  if type(I.lib) == "table" then
    st.inst.lib = { pub = I.lib.pub, of = I.lib.of, note = I.lib.note }
  end
  st.test = { done = (X.phase == "done"), ok = X.ok, n = X.n, i = X.i, cancelled = X.cancelled and true or false,
              xset = X.xset and true or false, fails = copyFails(X.fails, true), more = copyNames(X.more, 2000),
              nfails = X.nfails or #X.fails }
  st.dev = S.dev
  return st
end

-- applies the table from on.restore (called after the start check)
function App.applySaved()
  local st = S.saved
  local known = App.savedFails()
  S.saved = nil
  if type(st) ~= "table" or st.fmt ~= 1 or st.ver ~= DATA.version then return false end
  local I, X = S.inst, S.test
  if type(st.inst) == "table" then
    local si = st.inst
    I.variant = plainNumber(si.variant, 1, 4)
    if si.form == "matrix" or si.form == "list" then I.form = si.form end
    if type(si.formNote) == "string" then I.formNote = si.formNote end
    if type(si.counts) == "table" then
      for k = 1, 4 do I.counts[k] = plainNumber(si.counts[k], 0, 100000) or 0 end
    end
    if type(si.lib) == "table" then
      local pub, of = plainNumber(si.lib.pub, 0, 100000), plainNumber(si.lib.of, 0, 100000)
      if pub and of then
        I.lib = { pub = pub, of = of }
      elseif type(si.lib.note) == "string" then
        I.lib = { note = U.sub(si.lib.note, 1, 24) }
      end
    end
    -- the functions this device rejected stay "not installed": the status
    -- line and the report keep telling the truth after re-opening
    if known and S.inst.phase == "done" then Inst.assume(known) end
  end
  if type(st.test) == "table" and st.test.done then
    local sx = st.test
    X.phase = "done"
    X.n = plainNumber(sx.n, 0, 1000000) or 0
    X.ok = plainNumber(sx.ok, 0, 1000000) or 0
    X.i = plainNumber(sx.i, 0, 1000000) or X.n
    X.cancelled = sx.cancelled and true or false
    X.xset = sx.xset and true or false
    X.fails = copyFails(sx.fails, true)
    X.more = copyNames(sx.more, 2000)
    X.nfails = math.max(plainNumber(sx.nfails, 0, 1000000) or 0, #X.fails)
  end
  if type(st.dev) == "string" then S.dev = st.dev end
  -- user interface
  local items = Guide.menu()
  S.menu.sel = plainNumber(st.menuSel, 1, #items) or 1
  if type(st.list) == "table" then
    if st.list.search then
      Guide.openSearch(U.sub(tostring(st.list.filter or ""), 1, 24))
    else
      for k = 1, #items do
        if items[k].kind == "group" and items[k].id == st.list.group then Guide.openGroup(items[k]) end
      end
    end
    S.list.sel = plainNumber(st.list.sel, 1, math.max(1, #S.list.items)) or 1
  end
  S.screen = "menu"
  local formOk = false
  if type(st.form) == "table" and type(st.form.name) == "string" then
    local fi = Guide.funcIndex(st.form.name)
    if fi and Guide.openForm(fi) then
      local F = S.form
      if type(st.form.vals) == "table" then
        for i = 1, #F.fields do
          if type(st.form.vals[i]) == "string" then F.fields[i] = newField(U.sub(st.form.vals[i], 1, 200)) end
        end
      end
      F.focus = plainNumber(st.form.focus, 1, math.max(1, #F.fields)) or 1
      formOk = true
    end
  end
  local sc = st.screen
  if sc == "form" and formOk then
    S.screen = "form"
  elseif sc == "list" and #S.list.items > 0 then
    S.screen = "list"
  elseif sc == "tools" then
    S.screen = "tools"
  elseif sc == "report" then
    Rep.open("tools")
  elseif sc == "help" then
    S.help = { scroll = 0, max = 0, back = "menu" }
    S.screen = "help"
  else
    S.screen = "menu"
  end
  return true
end

-- ----------------------------------------------------------------------------
-- 11. Drawing helpers (valid only inside on.paint)
-- ----------------------------------------------------------------------------
local G = { font = nil, lh = {}, cw = {}, tw = {}, fitc = {}, wrapc = {}, count = 0 }

local function resetCaches()
  G.lh, G.cw, G.tw, G.fitc, G.wrapc, G.count = {}, {}, {}, {}, {}, 0
end

local function noteCache()
  G.count = G.count + 1
  if G.count > 1500 then
    G.tw, G.fitc, G.wrapc, G.count = {}, {}, {}, 0
  end
end

local function setFont(gc, key)
  if G.font ~= key then
    local f = FONTS[key] or FONTS.body
    gc:setFont(f[1], f[2], f[3])                    -- guide p.31
    G.font = key
  end
end

local function setColor(gc, c)
  gc:setColorRGB(c[1], c[2], c[3])                  -- guide p.31
end

local function lineH(gc, key)
  local h = G.lh[key]
  if not h then
    setFont(gc, key)
    h = gc:getStringHeight("Ag")                    -- guide p.31
    if type(h) ~= "number" or h < 4 then h = (FONTS[key] or FONTS.body)[3] * 2 end
    h = math.floor(h + 0.5)
    G.lh[key] = h
  end
  return h
end

local function rawW(gc, key, s)
  setFont(gc, key)
  local w = gc:getStringWidth(s)                    -- guide p.31
  if type(w) ~= "number" then return 0 end
  return w
end

local function textW(gc, key, s)
  if s == nil or s == "" then return 0 end
  local c = G.tw[key]
  if not c then c = {}; G.tw[key] = c end
  local w = c[s]
  if not w then
    w = rawW(gc, key, s)
    c[s] = w
    noteCache()
  end
  return w
end

local function charW(gc, key, ch)
  local c = G.cw[key]
  if not c then c = {}; G.cw[key] = c end
  local w = c[ch]
  if not w then
    w = rawW(gc, key, ch)
    c[ch] = w
  end
  return w
end

-- longest beginning of s that fits into maxW pixels together with an ellipsis
local function cut(gc, key, s, maxW)
  local ck = key .. "|" .. maxW .. "|" .. s
  local r = G.fitc[ck]
  if r then return r end
  local ch = U.chars(s)
  local lo, hi = 0, #ch
  while lo < hi do
    local mid = math.floor((lo + hi + 1) / 2)
    if rawW(gc, key, table.concat(ch, "", 1, mid) .. ELL) <= maxW then lo = mid else hi = mid - 1 end
  end
  if lo == 0 then
    r = (rawW(gc, key, ELL) <= maxW) and ELL or ""
  else
    r = table.concat(ch, "", 1, lo):gsub("[ ]+$", "") .. ELL
  end
  G.fitc[ck] = r
  noteCache()
  return r
end

-- s shortened with an ellipsis so that it is at most maxW pixels wide
local function fit(gc, key, s, maxW)
  if s == nil or s == "" or maxW <= 0 then return "" end
  if textW(gc, key, s) <= maxW then return s end
  return cut(gc, key, s, maxW)
end

-- s with an ellipsis at its end ("there is more"), at most maxW pixels wide
local function withEll(gc, key, s, maxW)
  if rawW(gc, key, s .. ELL) <= maxW then return s .. ELL end
  return cut(gc, key, s, maxW)
end

local BREAK_AFTER = { [","] = true, [";"] = true, ["+"] = true, ["*"] = true, ["/"] = true,
                      ["="] = true, [")"] = true, ["-"] = true, [MINUS] = true, [">"] = true }
-- a line never starts with one of these (no full stop alone on the next line)
local NO_START = { ["."] = true, [","] = true, [";"] = true, [":"] = true, ["!"] = true, ["?"] = true,
                   [")"] = true, ["]"] = true, ["}"] = true }

-- word wrap: array of lines not wider than maxW (at most maxLines lines)
local function wrap(gc, key, s, maxW, maxLines)
  s = tostring(s or "")
  local ck = key .. "|" .. maxW .. "|" .. tostring(maxLines) .. "|" .. s
  local cached = G.wrapc[ck]
  if cached then return cached end
  local out = {}
  if maxW < 12 then
    out[1] = s
    return out
  end
  local ch = U.chars(s)
  local n = #ch
  local i = 1
  while i <= n do
    while #out > 0 and i <= n and ch[i] == " " do i = i + 1 end
    if i > n then break end
    local w, j, lastBreak, lastSpace = 0, i, nil, nil
    while j <= n do
      local c = ch[j]
      if c == "\n" then break end
      local cw = charW(gc, key, c)
      if w + cw > maxW - 1 and j > i then break end
      w = w + cw
      if not NO_START[ch[j + 1] or ""] then
        if c == " " then
          lastBreak, lastSpace = j, j
        elseif BREAK_AFTER[c] then
          lastBreak = j
        end
      end
      j = j + 1
    end
    local e
    if j > n or ch[j] == "\n" or ch[j] == " " then
      e = j - 1                 -- everything fits, or the next character is a gap
    elseif lastSpace and (lastSpace - i) * 5 >= (j - i) * 3 then
      e = lastSpace             -- prose: break at a space ("0.1-sample" stays together)
    elseif lastBreak then
      e = lastBreak             -- break after the last space / operator
    else
      e = j - 1                 -- one long word: break anywhere
    end
    local line = table.concat(ch, "", i, e)
    line = line:gsub("[ ]+$", "")
    -- the sum of the character widths may differ from the real width
    while rawW(gc, key, line) > maxW and e > i do
      e = e - 1
      line = table.concat(ch, "", i, e)
    end
    out[#out + 1] = line
    i = e + 1
    if ch[i] == "\n" then i = i + 1 end
    if maxLines and #out >= maxLines and i <= n then
      out[#out] = withEll(gc, key, out[#out], maxW)
      break
    end
  end
  if #out == 0 then out[1] = "" end
  G.wrapc[ck] = out
  noteCache()
  return out
end

local floor = math.floor

-- all drawing goes through these four helpers; positions are whole pixels
local function drawText(gc, key, col, s, x, y)
  if s == nil or s == "" then return end
  setFont(gc, key)
  setColor(gc, col)
  gc:drawString(s, floor(x), floor(y), "top")       -- guide p.30
end

local function fillRect(gc, col, x, y, w, h)
  w, h = floor(w), floor(h)
  if w <= 0 or h <= 0 then return end
  setColor(gc, col)
  gc:fillRect(floor(x), floor(y), w, h)             -- guide p.31
end

local function strokeRect(gc, col, x, y, w, h)
  w, h = floor(w), floor(h)
  if w <= 0 or h <= 0 then return end
  setColor(gc, col)
  gc:drawRect(floor(x), floor(y), w, h)             -- guide p.30
end

local function hline(gc, col, x1, y, x2)
  setColor(gc, col)
  gc:drawLine(floor(x1), floor(y), floor(x2), floor(y))   -- guide p.30
end

local function scrollbar(gc, x, y, h, total, visible, first)
  if total <= visible or h < 12 then return end
  fillRect(gc, C.grid, x, y, 3, h)
  local th = math.max(8, math.floor(h * visible / total))
  local ty = y + math.floor((h - th) * (first - 1) / (total - visible) + 0.5)
  fillRect(gc, C.thumb, x, ty, 3, th)
end

-- white page with title bar and footer; returns top and bottom of the content
local function frame(gc, title, foot, info)
  local W, H = S.W, S.H
  fillRect(gc, C.white, 0, 0, W, H)
  local th = lineH(gc, "title") + 2
  fillRect(gc, C.bar, 0, 0, W, th)
  local iw = 0
  if info and info ~= "" then
    iw = textW(gc, "small", info) + 8
    if iw < W / 2 then
      drawText(gc, "small", C.barInfo, info, W - iw + 4, 1 + math.max(0, lineH(gc, "title") - lineH(gc, "small")))
    else
      iw = 0
    end
  end
  drawText(gc, "title", C.white, fit(gc, "title", title or "", W - 8 - iw), 4, 1)
  local text = S.msg or foot or ""
  local fkey = "small"
  if textW(gc, "small", text) > W - 6 then fkey = "tiny" end
  local fh = lineH(gc, fkey) + 2
  fillRect(gc, C.footBg, 0, H - fh, W, fh)
  hline(gc, C.line, 0, H - fh, W)
  drawText(gc, fkey, S.msg and C.ok or C.dim, fit(gc, fkey, text, W - 6), 3, H - fh + 1)
  return th + 1, H - fh - 1
end

-- list with selection bar and scroll bar; returns the corrected first row
local function drawList(gc, y0, y1, n, sel, first, rowH, kind, drawRow)
  local W = S.W
  local h = y1 - y0
  local vis = math.floor(h / rowH)
  if vis < 1 then vis = 1 end
  if sel < first then first = sel end
  if sel > first + vis - 1 then first = sel - vis + 1 end
  if first > n - vis + 1 then first = n - vis + 1 end
  if first < 1 then first = 1 end
  local sbw = (n > vis) and 6 or 0
  local last = math.min(n, first + vis - 1)
  for i = first, last do
    local y = y0 + (i - first) * rowH
    if i == sel then fillRect(gc, C.selBg, 0, y, W - sbw, rowH) end
    drawRow(i, y, W - sbw, i == sel)
    S.hits[#S.hits + 1] = { 0, y, W - sbw, y + rowH, kind, i }
  end
  if sbw > 0 then scrollbar(gc, W - 4, y0, h, n, vis, first) end
  return first
end

-- visual lines { h =, sep =, rule =, [1..] = { x =, t =, f =, c = } } with
-- vertical scrolling; returns the corrected scroll value and its maximum
local function drawLines(gc, lines, y0, y1, scroll)
  local n = #lines
  local h = y1 - y0
  if n == 0 or h <= 0 then return 0, 0 end
  local acc, cnt = 0, 0
  for i = n, 1, -1 do
    acc = acc + lines[i].h
    if acc > h then break end
    cnt = cnt + 1
  end
  if cnt < 1 then cnt = 1 end
  local maxTop = n - cnt + 1
  if maxTop < 1 then maxTop = 1 end
  local top = (tonumber(scroll) or 0) + 1
  if top > maxTop then top = maxTop end
  if top < 1 then top = 1 end
  local y = y0
  local i = top
  local wide = S.W - ((maxTop > 1) and 8 or 3)
  while i <= n do
    local ln = lines[i]
    if y + ln.h > y1 and i > top then break end
    if ln.sep then hline(gc, C.grid, 3, y, wide) end
    if ln.rule then hline(gc, C.line, 3, y + 1, wide) end
    for k = 1, #ln do
      local sg = ln[k]
      drawText(gc, sg.f, sg.c, sg.t, sg.x, y + (sg.dy or 0))
    end
    y = y + ln.h
    i = i + 1
  end
  if maxTop > 1 then scrollbar(gc, S.W - 4, y0, h, n, cnt, top) end
  return top - 1, maxTop - 1
end

-- source lines { t =, c = colour key, f = font key } -> wrapped visual lines
local function layoutText(gc, src, W)
  local out = {}
  for i = 1, #src do
    local s = src[i]
    local f = s.f or "small"
    local lh = lineH(gc, f) + 1
    if s.t == nil or s.t == "" then
      out[#out + 1] = { h = math.floor(lh / 2) }
    else
      local parts = wrap(gc, f, s.t, W - 16)
      for k = 1, #parts do
        out[#out + 1] = { h = lh, { x = (k > 1) and 13 or 5, t = parts[k], f = f, c = C[s.c or "fg"] or C.fg } }
      end
    end
  end
  return out
end

-- input field; the focused field scrolls so that the caret stays visible
local function drawField(gc, f, x, y, w, h, focused)
  if w < 8 or h < 4 then return end
  fillRect(gc, focused and C.focusBg or C.white, x, y, w, h)
  strokeRect(gc, focused and C.accent or C.line, x, y, w, h)
  local pad = 3
  local avail = w - 2 * pad - 1
  local ty = y + math.max(1, math.floor((h - lineH(gc, "body")) / 2))
  local n = #f.ch
  if not focused then
    drawText(gc, "body", C.fg, fit(gc, "body", table.concat(f.ch), avail), x + pad, ty)
    return
  end
  if f.caret > n then f.caret = n end
  if f.caret < 0 then f.caret = 0 end
  if f.off > f.caret then f.off = f.caret end
  if f.off < 0 then f.off = 0 end
  -- scroll right until the caret is inside the box
  while f.off < f.caret and rawW(gc, "body", table.concat(f.ch, "", f.off + 1, f.caret)) > avail - 2 do
    f.off = f.off + 1
  end
  -- scroll back when there is room again
  while f.off > 0 and rawW(gc, "body", table.concat(f.ch, "", f.off, n)) <= avail - 2 do
    f.off = f.off - 1
  end
  -- longest piece that fits into the box
  local e = n
  while e > f.caret and rawW(gc, "body", table.concat(f.ch, "", f.off + 1, e)) > avail do
    e = e - 1
  end
  local shown = table.concat(f.ch, "", f.off + 1, e)
  if f.sel and n > 0 then
    -- "selected": typing replaces the whole text
    fillRect(gc, C.selBg, x + pad - 1, y + 2, math.min(avail + 2, rawW(gc, "body", shown) + 2), h - 3)
  end
  drawText(gc, "body", C.fg, shown, x + pad, ty)
  local cx = x + pad + rawW(gc, "body", table.concat(f.ch, "", f.off + 1, f.caret))
  fillRect(gc, C.accent, cx, y + 2, 2, h - 3)
end

-- wrapped paragraph that stops at the lower edge; returns the next y
local function para(gc, key, col, text, x, y, w, bottom)
  local lh = lineH(gc, key)
  local lines = wrap(gc, key, text, w)
  for k = 1, #lines do
    if y + lh > bottom then break end
    drawText(gc, key, col, fit(gc, key, lines[k], w), x, y)
    y = y + lh
  end
  return y
end

-- ----------------------------------------------------------------------------
-- 12. Screens: painting
-- ----------------------------------------------------------------------------
-- room between title bar and footer (estimate that needs no frame() call)
local function pageRoom(gc)
  return S.H - lineH(gc, "title") - lineH(gc, "small") - 8
end

function Paint.boot(gc)
  local top, bottom = frame(gc, "MATHE", "", "v" .. tostring(DATA.version))
  local W = S.W
  local y = para(gc, "big", C.accent, TXT.bootHead, 8, top + 8, W - 16, bottom)
  if #DATA.defs == 0 and S.started then
    para(gc, "body", C.fg, TXT.noData, 8, y + 6, W - 16, bottom)
    return
  end
  y = para(gc, "body", C.fg, TXT.bootBody, 8, y + 6, W - 16, bottom)
  if Q.state() then
    -- no timer tick arrives: the work is done by key presses
    para(gc, "bold", C.warn, TXT.deadBoot, 8, y + 6, W - 16, bottom)
  else
    para(gc, "small", C.dim, TXT.bootStuck, 8, y + 6, W - 16, bottom)
  end
end

function Paint.install(gc)
  local test = (S.prog.mode == "test")
  local I, X = S.inst, S.test
  local top, bottom = frame(gc, test and TXT.testTitle or TXT.instTitle, test and TXT.footSkip or TXT.footCancel)
  local W = S.W
  local i, n, fails, head, body, wait, label
  if test then
    i, n, fails = X.i, X.n, #X.fails
    head, body, wait = TXT.testHead, TXT.testBody, TXT.testWait
    label = X.auto and TXT.testStep or TXT.testHead
  else
    i, n, fails = I.i, I.n, I.runFails or 0
    head = I.auto and TXT.instHead or TXT.tInstall
    body, wait = TXT.instBody, TXT.instWait
    if I.auto then body = body .. " " .. TXT.instTime end
    if I.phase == "probe" then
      label = TXT.instProbe
    elseif AUTO_SELFTEST and #DATA.tests > 0 then
      label = TXT.instStep
    else
      label = TXT.instWord
    end
  end
  -- the step line and the bar are the important part: reserve their room
  local progH = lineH(gc, "bold") + 2
  local barH = 16
  local need = progH + barH
  local y = top + 5
  if bottom - top >= need + 4 * progH then
    y = para(gc, "big", C.accent, head, 8, y, W - 16, bottom - need) + 2
  end
  y = para(gc, "body", C.fg, body, 8, y, W - 16, bottom - need - 4)
  if Q.state() then
    -- no timer tick arrives: the work is done by key presses
    y = para(gc, "bold", C.warn, TXT.deadWait, 8, y, W - 16, bottom - need - 2)
  else
    y = para(gc, "body", C.fg, wait, 8, y, W - 16, bottom - need - 2)
  end
  y = y + 5
  if y + progH <= bottom + 2 then
    local count = ""
    if test or I.phase ~= "probe" then count = string.format(TXT.progCount, i, n) end
    local cw = textW(gc, "bold", count)
    drawText(gc, "bold", C.fg, count, W - 16 - cw, y)
    drawText(gc, "bold", C.accent, fit(gc, "bold", label, W - 40 - cw), 16, y)
    y = y + progH
  end
  local bw = W - 32
  if bw > 10 and y + 12 <= bottom + 2 then
    strokeRect(gc, C.line, 16, y, bw, 12)
    if n > 0 and i > 0 then
      fillRect(gc, C.accent, 17, y + 1, math.floor((bw - 1) * math.min(i, n) / n), 11)
    end
    y = y + barH
  end
  if fails > 0 and y + lineH(gc, "small") <= bottom + 2 then
    drawText(gc, "small", C.bad, fit(gc, "small", string.format(TXT.progFails, fails), W - 24), 16, y)
  end
end

-- what the "finished" page has to say:
--   "ok"      everything installed (and tested)
--   "bad"     definitions or tests failed: read the report
--   "cancel"  the user stopped an installation that is not complete
local function doneState()
  local I, X = S.inst, S.test
  if I.cancelled and I.ok < I.n then return "cancel" end
  if I.ok < I.n then return "bad" end
  if X.phase == "done" and not X.cancelled and X.ok < X.n then return "bad" end
  return "ok"
end

function Paint.done(gc)
  local state = doneState()
  local I = S.inst
  local src = {}
  local function add(t, c, f) src[#src + 1] = { t = t, c = c, f = f } end
  if state == "cancel" then
    add(string.format(TXT.doneCancel, I.ok, I.n), "warn", "bold")
    add(string.format(TXT.doneMissing, I.n - I.ok), "fg", "body")
    add("", nil)
    add(TXT.doneResume, "accent", "bold")
    add(TXT.doneLater, "fg", "body")
    add("", nil)
  else
    if I.cancelled then add(TXT.doneKeep, "warn", "body") end
    if I.ok == 0 then
      add(TXT.doneInstNone, "bad", "bold")
      add(TXT.doneNoneNext, "fg", "body")
    elseif I.ok < I.n then
      add(string.format(TXT.doneInstBad, I.ok, I.n), "bad", "bold")
    else
      add(string.format(TXT.doneInstOk, I.ok), "ok", "bold")
    end
    if #DATA.tests > 0 and S.test.phase == "done" then
      local sum, col = Test.summary()
      add(sum, col, "bold")
    end
    if state == "bad" and I.ok > 0 then add(TXT.doneReport, "bad", "body") end
    if Inst.noLibrary() then add(TXT.noLib, "warn", "small") end
    add("", nil)
    if I.ok > 0 then
      add(TXT.doneSave, "accent", "big")
      add((state == "bad") and TXT.doneNextBad or TXT.doneNext, "fg", "body")
      add("", nil)
      if state == "ok" then
        -- (with problems the page stays short: the report is what matters then)
        local ex = DATA.funcs[1] and DATA.funcs[1].example or "hilfe()"
        add(string.format(TXT.doneCalc, tostring(ex)), "dim", "small")
      end
    end
  end
  -- what the developers need to know about this device, readable at a glance
  local info = string.format(TXT.doneInfo, VARIANT_LETTER[I.variant or 0] or "?", formName(I.form))
  if type(I.lib) == "table" and I.lib.pub then info = info .. string.format(TXT.doneLib, I.lib.pub, I.lib.of or 0) end
  local dev = S.devShort or S.dev
  if dev then info = info .. SEP .. dev end
  add(info, "dim", "small")
  local lines = layoutText(gc, src, S.W)
  local total = 0
  for k = 1, #lines do total = total + lines[k].h end
  local title, foot = TXT.doneTitleOk, TXT.doneFootOk
  if state == "bad" then
    title, foot = TXT.doneTitleBad, TXT.doneFootBad
  elseif state == "cancel" then
    title, foot = TXT.doneTitleCan, TXT.doneFootCan
  end
  if total > pageRoom(gc) then foot = foot .. TXT.footScroll end
  local top, bottom = frame(gc, title, foot)
  S.done.scroll, S.done.max = drawLines(gc, lines, top + 4, bottom, S.done.scroll)
end

function Paint.menu(gc)
  local items = Guide.menu()
  local top, bottom = frame(gc, TXT.menuTitle, TXT.menuFoot, "v" .. tostring(DATA.version))
  local M = S.menu
  local bh = lineH(gc, "body")
  local rowH = bh + 2
  local nrW = textW(gc, "body", "00")
  if M.sel > #items then M.sel = #items end
  if M.sel < 1 then M.sel = 1 end
  M.top = drawList(gc, top, bottom, #items, M.sel, M.top, rowH, "menu", function(i, y, w, sel)
    local it = items[i]
    if it.kind == "group" then
      local cnt = tostring(#it.funcs)
      local cw = textW(gc, "small", cnt)
      drawText(gc, "small", C.dim, cnt, w - cw - 4, y + 1 + math.max(0, bh - lineH(gc, "small")))
      local nr = (it.id and it.id > 0) and tostring(it.id) or ""
      drawText(gc, "body", C.dim, nr, 5 + nrW - textW(gc, "body", nr), y + 1)
      drawText(gc, "body", C.fg, fit(gc, "body", dsp(it.text), w - nrW - 22 - cw), 11 + nrW, y + 1)
    else
      drawText(gc, "bold", C.accent, fit(gc, "bold", it.text, w - 10), 5, y + 1)
    end
  end)
end

function Paint.list(gc)
  local L = S.list
  local W = S.W
  local n = #L.items
  if L.sel > n then L.sel = n end
  if L.sel < 1 then L.sel = 1 end
  local info = (n > 0) and (L.sel .. "/" .. n) or ""
  local top, bottom = frame(gc, dsp(L.title), L.search and TXT.searchFoot or TXT.listFoot, info)
  local bh, sh = lineH(gc, "body"), lineH(gc, "small")
  local y = top
  if L.search then
    local lw = textW(gc, "bold", TXT.searchLabel) + 6
    local boxH = bh + 4
    drawText(gc, "bold", C.fg, TXT.searchLabel, 5, y + 3)
    fillRect(gc, C.focusBg, 5 + lw, y + 1, W - 10 - lw, boxH)
    strokeRect(gc, C.accent, 5 + lw, y + 1, W - 10 - lw, boxH)
    if L.filter == "" then
      drawText(gc, "small", C.dim, fit(gc, "small", TXT.searchHint, W - 20 - lw), 9 + lw, y + 3 + math.max(0, bh - sh))
      fillRect(gc, C.accent, 7 + lw, y + 3, 2, boxH - 3)
    else
      local shown = fit(gc, "body", L.filter, W - 22 - lw)
      drawText(gc, "body", C.fg, shown, 8 + lw, y + 3)
      fillRect(gc, C.accent, 9 + lw + textW(gc, "body", shown), y + 3, 2, boxH - 3)
    end
    y = y + boxH + 4
  end
  if n == 0 then
    drawText(gc, "body", C.dim, fit(gc, "body", TXT.noMatch, W - 12), 6, y + 4)
    return
  end
  -- description panel: syntax line, kurz and hinweis of the selected function.
  -- Two text lines as a rule; it grows (up to four) when a hinweis needs them,
  -- so that the hinweis can always be read in full before the form opens.
  local sf = DATA.funcs[L.items[L.sel]]
  local hint = (type(sf.hinweis) == "string") and dsp(sf.hinweis) or ""
  local kl, hl = {}, {}
  local room = math.floor((bottom - y) / sh)             -- small lines that fit below the title
  if room > 6 then
    local maxText = math.min(4, room - 5)                -- keep three list rows
    kl = wrap(gc, "small", dsp(sf.kurz), W - 10, math.min(2, maxText))
    if hint ~= "" and maxText - #kl > 0 then
      hl = wrap(gc, "small", hint, W - 10, math.min(2, maxText - #kl))
    end
  end
  local pl = math.max(2, #kl + #hl)
  local dh = (room > 6) and ((pl + 1) * sh + 4) or 0
  local listBottom = bottom - dh
  if not L.nameW or L.nameWW ~= W then
    local mw = 0
    for k = 1, n do
      local f = DATA.funcs[L.items[k]]
      mw = math.max(mw, textW(gc, "bold", tostring(f.name or "")))
    end
    L.nameW = math.min(mw, math.floor(W * 0.42))
    L.nameWW = W
  end
  local nameW = L.nameW
  L.top = drawList(gc, y, listBottom, n, L.sel, L.top, bh + 2, "list", function(i, ry, w, sel)
    local f = DATA.funcs[L.items[i]]
    drawText(gc, "bold", C.fg, fit(gc, "bold", tostring(f.name or ""), nameW), 5, ry + 1)
    drawText(gc, "small", C.dim, fit(gc, "small", dsp(f.kurz), w - nameW - 16), 11 + nameW,
             ry + 1 + math.max(0, bh - sh))
  end)
  if dh > 0 then
    fillRect(gc, C.panel, 0, listBottom, W, dh)
    hline(gc, C.line, 0, listBottom, W)
    drawText(gc, "smallb", C.accent, fit(gc, "smallb", dsp(sf.syntax or sf.name), W - 10), 5, listBottom + 2)
    local py = listBottom + 2 + sh
    for k = 1, #kl do
      drawText(gc, "small", C.fg, kl[k], 5, py)
      py = py + sh
    end
    for k = 1, #hl do
      drawText(gc, "small", C.warn, hl[k], 5, py)
      py = py + sh
    end
  end
end

function Paint.form(gc)
  local F = S.form
  if not F then
    frame(gc, "MATHE", "")
    return
  end
  local fn = F.fn
  local params = fn.params or {}
  local W = S.W
  local top, bottom = frame(gc, dsp(fn.syntax or fn.name), TXT.formFoot)
  local sh, bh = lineH(gc, "small"), lineH(gc, "body")
  local n = #F.fields
  local kurz = dsp(fn.kurz)
  local hint = (type(fn.hinweis) == "string") and dsp(fn.hinweis) or ""
  local below = 2 * sh + 4               -- explanation of the focused field + the call
  local room = bottom - top - 1 - below
  -- layouts from roomy to tight: tall rows?, row height, lines of kurz, lines
  -- of hinweis.  The hinweis always keeps a line of its own (warn colour).
  local tallH = 2 * bh + 8
  local tries = {
    { true, tallH, 3, 2 }, { true, tallH, 2, 1 }, { false, bh + 6, 2, 2 }, { false, bh + 6, 2, 1 },
    { false, bh + 6, 1, 1 }, { false, bh + 4, 1, 1 },
  }
  local tall, rowH, kl, hl
  for k = 1, #tries do
    local t = tries[k]
    tall, rowH = t[1], t[2]
    kl = (kurz ~= "") and wrap(gc, "small", kurz, W - 10, t[3]) or {}
    hl = (hint ~= "") and wrap(gc, "small", hint, W - 10, t[4]) or {}
    local dn = #kl + #hl
    if dn * sh + ((dn > 0) and 2 or 0) + n * rowH <= room then break end
  end
  local y = top + 1
  for k = 1, #kl do
    drawText(gc, "small", C.dim, kl[k], 5, y)
    y = y + sh
  end
  for k = 1, #hl do
    drawText(gc, "small", C.warn, hl[k], 5, y)
    y = y + sh
  end
  if #kl + #hl > 0 then y = y + 2 end
  local rowsBottom = bottom - below
  local cutNote = nil                    -- explanation of the focused field when it was cut
  if n == 0 then
    drawText(gc, "body", C.fg, fit(gc, "body", TXT.noParams, W - 10), 5, y + 2)
  elseif tall then
    -- room enough: explanation on its own line, field over the full width
    F.top = 1
    if F.focus > n then F.focus = n end
    if F.focus < 1 then F.focus = 1 end
    for i = 1, n do
      local ry = y + (i - 1) * tallH
      local p = params[i] or {}
      local pn = fit(gc, "bold", dsp(p.n), math.floor(W * 0.4))
      drawText(gc, "bold", C.fg, pn, 5, ry + 1)
      local nameW = textW(gc, "bold", pn)
      local d = dsp(p.d)
      local shown = fit(gc, "small", d, W - 16 - nameW)
      drawText(gc, "small", C.dim, shown, 11 + nameW, ry + 1 + math.max(0, bh - sh))
      if i == F.focus and shown ~= d then cutNote = dsp(p.n) .. ": " .. d end
      drawField(gc, F.fields[i], 5, ry + bh + 2, W - 10, bh + 4, i == F.focus)
      S.hits[#S.hits + 1] = { 0, ry, W, ry + tallH, "field", i }
    end
  else
    local vis = math.floor((rowsBottom - y) / rowH)
    if vis < 1 then vis = 1 end
    if F.focus > n then F.focus = n end
    if F.focus < 1 then F.focus = 1 end
    if F.focus < F.top then F.top = F.focus end
    if F.focus > F.top + vis - 1 then F.top = F.focus - vis + 1 end
    if F.top > n - vis + 1 then F.top = n - vis + 1 end
    if F.top < 1 then F.top = 1 end
    local sbw = (n > vis) and 6 or 0
    if not F.lw or F.lwW ~= W then
      local mw = 0
      for i = 1, n do
        local p = params[i] or {}
        local w = textW(gc, "bold", dsp(p.n)) + 5 + textW(gc, "small", dsp(p.d))
        if w > mw then mw = w end
      end
      F.lw = math.max(math.floor(W * 0.22), math.min(mw + 8, math.floor(W * 0.5)))
      F.lwW = W
    end
    local lw = F.lw
    local toff = math.max(1, math.floor((rowH - bh) / 2))
    for i = F.top, math.min(n, F.top + vis - 1) do
      local ry = y + (i - F.top) * rowH
      local p = params[i] or {}
      local pn = fit(gc, "bold", dsp(p.n), lw - 4)
      drawText(gc, "bold", C.fg, pn, 5, ry + toff)
      local nameW = textW(gc, "bold", pn)
      local restW = lw - 9 - nameW
      if restW > 24 then
        drawText(gc, "small", C.dim, fit(gc, "small", dsp(p.d), restW), 10 + nameW,
                 ry + toff + math.max(0, bh - sh))
      end
      drawField(gc, F.fields[i], 5 + lw, ry + 1, W - 10 - lw - sbw, rowH - 2, i == F.focus)
      S.hits[#S.hits + 1] = { 0, ry, W - sbw, ry + rowH, "field", i }
    end
    if sbw > 0 then scrollbar(gc, W - 4, y, vis * rowH, n, vis, F.top) end
    local p = params[F.focus] or {}
    cutNote = dsp(p.n) .. ": " .. dsp(p.d)
  end
  local hy = bottom - below + 2
  if F.note then
    drawText(gc, "small", C.bad, fit(gc, "small", F.note, W - 10), 5, hy)
  elseif cutNote then
    drawText(gc, "small", C.fg, fit(gc, "small", cutNote, W - 10), 5, hy)
  end
  drawText(gc, "small", C.accent, fit(gc, "small", TXT.callLabel .. Guide.compose(F, true), W - 10), 5, hy + sh)
end

-- texts of a grid with decimals rounded to digits significant digits
local function gridCells(V, digits)
  local src = (V.dec and V.rowsA) or V.rows
  local raw = (V.dec and V.rawA) or V.raw
  if digits >= SIG_DIGITS or not raw then return src end
  local out = {}
  for i = 1, #src do
    local r = {}
    for c = 1, #src[i] do
      local t = raw[i] and raw[i][c]
      r[c] = t and P.shorten(t, digits) or src[i][c]
    end
    out[i] = r
  end
  return out
end

-- font for the cells, font for the head, digits: from readable to compact
local GRID_TRY = {
  { "body", "bold", SIG_DIGITS }, { "small", "smallb", SIG_DIGITS }, { "small", "smallb", 8 },
  { "small", "smallb", 6 },
}

-- Visual lines of a grid view (numeric matrix or label table with 3+ columns).
-- A matrix that is wider than the page must never look complete:
--   * all columns are shown if they fit - in the normal font, else in the
--     small font, else with fewer digits (a note says so)
--   * if they still do not fit, the page shows as many columns as it can,
--     "<<" / ">>" mark hidden columns and V.first, V.last, V.ncol say which
--     columns are on the page (title bar: "Spalten 2-3 von 8")
--   * a matrix without column titles gets column and row numbers
-- returns the head line (column titles / numbers) or nil; rows go to lines
local function layoutGrid(gc, V, W, lines)
  local base = (V.dec and V.rowsA) or V.rows
  local ncol = 0
  for i = 1, #base do
    if #base[i] > ncol then ncol = #base[i] end
  end
  if V.titles and #V.titles > ncol then ncol = #V.titles end
  V.more, V.paged, V.digits, V.ncol = false, false, nil, 0
  if ncol == 0 then return nil end
  local fixed = V.labelCol and 1 or 0
  local nval = math.max(1, ncol - fixed)
  local numbered = not V.titles and not V.labelCol      -- plain matrix: row and column numbers
  local cap = math.floor(W * 0.42)
  local markW = textW(gc, "smallb", ">>") + 4
  local function headText(c)
    if V.titles then return tostring(V.titles[c] or "") end
    if c <= fixed then return "" end
    return tostring(c - fixed)
  end
  local key, hkey, cells, cw, rnW
  local function measure(try)
    key, hkey = try[1], try[2]
    cells = gridCells(V, try[3])
    rnW = numbered and (textW(gc, "small", tostring(#cells)) + 8) or 0
    cw = {}
    local total = rnW
    for c = 1, ncol do
      local w = textW(gc, hkey, headText(c))
      local ck = (c == 1 and V.labelCol) and hkey or key
      for i = 1, #cells do
        if cells[i][c] then w = math.max(w, textW(gc, ck, cells[i][c])) end
      end
      cw[c] = math.min(w, cap) + 10
      total = total + cw[c]
    end
    return total
  end
  local fits = false
  for k = 1, #GRID_TRY do
    if 5 + measure(GRID_TRY[k]) <= W - 8 then
      fits = true
      if GRID_TRY[k][3] < SIG_DIGITS then V.digits = GRID_TRY[k][3] end
      break
    end
  end
  if not fits then measure(GRID_TRY[2]) end              -- pages of columns: small font, all digits
  if not V.col or V.col < 1 then V.col = 1 end
  if fits then V.col = 1 end
  if V.col > nval then V.col = nval end
  local cols = {}
  local x = 5 + rnW
  if not fits and V.col > 1 then x = x + markW end
  if fixed == 1 then
    cols[1] = { c = 1, x = x, w = cw[1] }
    x = x + cw[1]
  end
  local right = fits and (W - 8) or (W - 8 - markW)
  local first, last = fixed + V.col, fixed
  for c = first, ncol do
    if x + cw[c] > right and #cols > fixed then break end
    cols[#cols + 1] = { c = c, x = x, w = math.min(cw[c], math.max(20, right - x)) }
    x = x + cw[c]
    last = c
  end
  V.more = last < ncol
  V.paged = V.more or V.col > 1
  V.ncol, V.first, V.last = nval, first - fixed, math.max(first, last) - fixed
  local sh = lineH(gc, "small")
  local lh = lineH(gc, key)
  local head = nil
  if V.titles or numbered or V.paged then
    head = { h = sh + 3 }
    for k = 1, #cols do
      local col = cols[k]
      local t = fit(gc, hkey, headText(col.c), col.w - 6)
      head[#head + 1] = { x = col.x + col.w - 6 - textW(gc, hkey, t), t = t, f = hkey, c = C.accent }
    end
    if V.col > 1 then head[#head + 1] = { x = 5 + rnW, t = "<<", f = "smallb", c = C.bad } end
    if V.more then head[#head + 1] = { x = W - 6 - markW, t = ">>", f = "smallb", c = C.bad } end
  end
  for i = 1, #cells do
    local line = { h = lh + 1, sep = (i > 1) }
    if numbered then
      line[#line + 1] = { x = 5, t = tostring(i), f = "small", c = C.dim, dy = math.max(0, lh - sh) }
    end
    for k = 1, #cols do
      local col = cols[k]
      local isLabel = (col.c == 1 and V.labelCol)
      local ck = isLabel and hkey or key
      local t = fit(gc, ck, cells[i][col.c] or "", col.w - 6)
      local tx = col.x
      if not isLabel then tx = col.x + col.w - 6 - textW(gc, ck, t) end
      line[#line + 1] = { x = tx, t = t, f = ck, c = C.fg }
    end
    lines[#lines + 1] = line
  end
  return head
end

-- visual lines of the result page (cached in R.lay until width/view changes):
--   lay.fixed  lines that stay at the top (grids: call, note, column head)
--   lay.lines  lines that scroll
local function layoutResult(gc, R, W)
  local V = R.view
  local key = W .. ":" .. tostring(V and V.col) .. ":" .. tostring(V and V.dec)
  if R.lay and R.layKey == key then return R.lay end
  local lines, fixed = {}, {}
  local sh, bh = lineH(gc, "small"), lineH(gc, "body")
  local grid = (not R.err) and V and V.kind == "grid"
  local callLines = wrap(gc, "small", TXT.callLabel .. tostring(R.call), W - 12, 2)
  local into = grid and fixed or lines
  for k = 1, #callLines do
    into[#into + 1] = { h = sh, { x = 5, t = callLines[k], f = "small", c = C.accent } }
  end
  into[#into + 1] = { h = 4, rule = true }
  local n0 = #lines
  if R.err then
    local parts = wrap(gc, "bold", R.err, W - 12)
    for k = 1, #parts do
      lines[#lines + 1] = { h = bh + 1, { x = 5, t = parts[k], f = "bold", c = C.bad } }
    end
    lines[#lines + 1] = { h = 4 }
    parts = wrap(gc, "small", TXT.errHint, W - 12)
    for k = 1, #parts do
      lines[#lines + 1] = { h = sh, { x = 5, t = parts[k], f = "small", c = C.dim } }
    end
  elseif not V then
    lines[#lines + 1] = { h = bh, { x = 5, t = TXT.errNoResult, f = "bold", c = C.bad } }
  elseif V.kind == "text" then
    local parts = wrap(gc, "bold", V.text, W - 12)
    for k = 1, #parts do
      lines[#lines + 1] = { h = bh + 1, { x = 5, t = parts[k], f = "bold", c = V.color or C.fg } }
    end
  elseif V.kind == "value" then
    lines[#lines + 1] = { h = sh + 1, { x = 5, t = TXT.resLabel, f = "small", c = C.dim } }
    local parts = wrap(gc, "big", V.exact, W - 12)
    for k = 1, #parts do
      lines[#lines + 1] = { h = lineH(gc, "big") + 1, { x = 5, t = parts[k], f = "big", c = C.fg } }
    end
    if V.approx then
      parts = wrap(gc, "body", APPROX .. " " .. V.approx, W - 12)
      for k = 1, #parts do
        lines[#lines + 1] = { h = bh + 1, { x = 5, t = parts[k], f = "body", c = C.dec } }
      end
    end
  elseif V.kind == "table" then
    local lw = 0
    for i = 1, #V.rows do
      lw = math.max(lw, textW(gc, "bold", V.rows[i].label))
    end
    lw = math.min(lw + 10, math.floor(W * 0.45))
    local xw = W - 14 - lw
    for i = 1, #V.rows do
      local r = V.rows[i]
      local label = { x = 5, t = fit(gc, "bold", r.label, lw - 6), f = "bold", c = C.fg }
      local at = r.approx and (APPROX .. " " .. r.approx) or nil
      if at and textW(gc, "body", r.exact) + 12 + textW(gc, "body", at) <= xw then
        -- exact value and decimal value side by side
        lines[#lines + 1] = { h = bh + 1, sep = (i > 1), label,
          { x = 5 + lw, t = r.exact, f = "body", c = r.color or C.fg },
          { x = W - 9 - textW(gc, "body", at), t = at, f = "body", c = C.dec } }
      else
        local parts = wrap(gc, "body", r.exact, xw)
        for k = 1, #parts do
          local line = { h = bh + 1, sep = (k == 1 and i > 1) }
          if k == 1 then line[#line + 1] = label end
          line[#line + 1] = { x = 5 + lw, t = parts[k], f = "body", c = r.color or C.fg }
          lines[#lines + 1] = line
        end
        if at then
          local ap = wrap(gc, "body", at, xw)
          for k = 1, #ap do
            lines[#lines + 1] = { h = bh + 1, { x = 5 + lw, t = ap[k], f = "body", c = C.dec } }
          end
        end
      end
    end
  elseif V.kind == "grid" then
    local head = layoutGrid(gc, V, W, lines)
    if V.digits then
      fixed[#fixed + 1] = { h = sh + 1, { x = 5, t = string.format(TXT.gridRounded, V.digits), f = "small", c = C.warn } }
    end
    if head then
      fixed[#fixed + 1] = head
      fixed[#fixed + 1] = { h = 2, rule = true }
    end
  end
  if #lines == n0 then
    -- never a blank page: show what the calculator answered
    local raw = U.trim(tostring(R.raw or ""))
    if raw == "" then raw = TXT.errNoResult end
    local parts = wrap(gc, "bold", raw, W - 12)
    for k = 1, #parts do
      lines[#lines + 1] = { h = bh + 1, { x = 5, t = parts[k], f = "bold", c = C.fg } }
    end
  end
  R.lay = { lines = lines, fixed = fixed }
  R.layKey = key
  return R.lay
end

function Paint.result(gc)
  local R = S.result
  if not R then
    frame(gc, "MATHE", "")
    return
  end
  local W = S.W
  local name = tostring(R.fn and R.fn.name or "")
  if R.busy then
    local top, bottom = frame(gc, string.format(TXT.resTitle, name), TXT.footCancel)
    local bh = lineH(gc, "big")
    local by = top + math.max(4, math.floor((bottom - top - bh) / 2))
    drawText(gc, "big", C.accent, TXT.busy, math.max(4, math.floor((W - textW(gc, "big", TXT.busy)) / 2)), by)
    if Q.state() and by + bh + lineH(gc, "bold") + 6 <= bottom then
      -- no timer tick arrives: the work is done by key presses
      local t = fit(gc, "bold", TXT.deadBusy, W - 12)
      drawText(gc, "bold", C.warn, t, math.max(4, math.floor((W - textW(gc, "bold", t)) / 2)), by + bh + 6)
    end
    return
  end
  local lay = layoutResult(gc, R, W)
  local V = R.view
  local total = 0
  for i = 1, #lay.fixed do total = total + lay.fixed[i].h end
  for i = 1, #lay.lines do total = total + lay.lines[i].h end
  local tall = total > pageRoom(gc)
  local foot = tall and TXT.resFootScroll or TXT.resFoot
  local info = nil
  if not R.err and V and V.kind == "grid" then
    if V.paged then
      -- columns are hidden: say which ones are on the page
      foot = V.rowsA and TXT.resFootColsDec or TXT.resFootCols
      if V.first == V.last then
        info = string.format(TXT.gridCol, V.first, V.ncol)
      else
        info = string.format(TXT.gridCols, V.first, V.last, V.ncol)
      end
    elseif V.rowsA then
      foot = TXT.resFootGrid
    end
  end
  local top, bottom = frame(gc, string.format(TXT.resTitle, name), foot, info)
  local y = top + 1
  for i = 1, #lay.fixed do
    local ln = lay.fixed[i]
    if y + ln.h > bottom then break end
    if ln.rule then hline(gc, C.line, 3, y + 1, W - 8) end
    for k = 1, #ln do
      local sg = ln[k]
      drawText(gc, sg.f, sg.c, sg.t, sg.x, y + (sg.dy or 0))
    end
    y = y + ln.h
  end
  R.scroll, R.max = drawLines(gc, lay.lines, y, bottom, R.scroll)
end

function Paint.xask(gc)
  local top, bottom = frame(gc, TXT.xTitle, TXT.xFoot)
  local W = S.W
  local y = para(gc, "bold", C.bad, TXT.xText, 8, top + 8, W - 16, bottom)
  para(gc, "body", C.fg, TXT.xWhy, 8, y + 6, W - 16, bottom)
end

local TOOL_ITEMS = { TXT.tTest, TXT.tInstall, TXT.tReport }

function Paint.tools(gc)
  local top, bottom = frame(gc, TXT.toolsTitle, TXT.toolsFoot)
  local W = S.W
  local bh, sh = lineH(gc, "body"), lineH(gc, "small")
  local rowH = bh + 4
  local Tl = S.tools
  if Tl.sel > #TOOL_ITEMS then Tl.sel = #TOOL_ITEMS end
  if Tl.sel < 1 then Tl.sel = 1 end
  local listBottom = math.min(bottom, top + 2 + #TOOL_ITEMS * rowH)
  Tl.top = drawList(gc, top + 2, listBottom, #TOOL_ITEMS, Tl.sel, Tl.top or 1, rowH, "tools", function(i, y, w, sel)
    drawText(gc, "bold", C.accent, fit(gc, "bold", TOOL_ITEMS[i], w - 12), 8, y + 2)
  end)
  local y = listBottom + 6
  hline(gc, C.line, 3, y - 3, W - 4)
  local I = S.inst
  local n = math.max(I.n, #DATA.defs)
  local src = {}
  src[1] = { t = string.format(TXT.stInstalled, I.ok, n), c = (I.present and "ok" or "bad") }
  if I.phase == "done" and I.ok < n then
    local miss = n - I.ok
    src[#src + 1] = { t = (miss == 1) and TXT.stMissing1 or string.format(TXT.stMissing, miss), c = "bad" }
  end
  local sum, col = Test.summary()
  src[#src + 1] = { t = sum, c = col }
  src[#src + 1] = { t = string.format(TXT.stVersion, tostring(DATA.version)), c = "dim" }
  for k = 1, #src do
    if y + sh > bottom then break end
    drawText(gc, "small", C[src[k].c] or C.fg, fit(gc, "small", src[k].t, W - 12), 6, y)
    y = y + sh + 1
  end
end

function Paint.confirm(gc)
  local top, bottom = frame(gc, TXT.cfTitle, TXT.cfFoot)
  local W = S.W
  local y = para(gc, "big", C.accent, TXT.cfHead, 8, top + 8, W - 16, bottom)
  y = para(gc, "body", C.fg, TXT.cfText, 8, y + 6, W - 16, bottom)
  y = para(gc, "bold", C.fg, TXT.cfYes, 8, y + 8, W - 16, bottom)
  para(gc, "bold", C.fg, TXT.cfNo, 8, y + 2, W - 16, bottom)
end

-- page of wrapped text lines with vertical scrolling (report, help, description)
local function paintPage(gc, pg, title, foot, src)
  local top, bottom = frame(gc, title, foot)
  if not pg.lay or pg.layW ~= S.W then
    pg.lay = layoutText(gc, src() or {}, S.W)
    pg.layW = S.W
  end
  pg.scroll, pg.max = drawLines(gc, pg.lay, top + 2, bottom, pg.scroll)
end

function Paint.report(gc)
  paintPage(gc, S.rep, TXT.repTitle, TXT.repFoot, function() return S.rep.src end)
end

function Paint.info(gc)
  local Ip = S.info
  if not Ip then
    frame(gc, "MATHE", "")
    return
  end
  paintPage(gc, Ip, string.format(TXT.infoTitle, tostring(Ip.fn and Ip.fn.name or "")), TXT.scrollFoot,
            function() return Ip.src end)
end

local HELP = {
  { t = "So rechnest du", c = "accent", f = "bold" },
  { t = T"Im Hauptmen{ue} ein Kapitel w{ae}hlen, dann eine Funktion. Werte in die Felder tippen und enter dr{ue}cken." },
  { t = T"Die gesuchte Gr{oe}{ss}e als x eingeben. Dezimalzahlen mit Punkt schreiben: 0.06 (nicht 0,06)." },
  { t = T"Ein farbig markierter Wert wird beim Tippen ersetzt. Pfeil links oder rechts: den Wert nur {ae}ndern." },
  { t = "" },
  { t = "Tasten", c = "accent", f = "bold" },
  { t = T"Pfeile: w{ae}hlen und bl{ae}ttern" },
  { t = T"enter: {oe}ffnen oder rechnen {dot} esc: zur{ue}ck" },
  { t = T"tab: n{ae}chstes Feld {dot} del: Zeichen l{oe}schen" },
  { t = T"ctrl + del: Feld leeren {dot} menu: Men{ue} dieser Seite" },
  { t = T"ctrl + trig in Liste oder Formular: ganze Beschreibung der Funktion (auch: menu > Beschreibung)" },
  { t = T"Im Hauptmen{ue}: Zahl tippen = Kapitel mit dieser Nummer" },
  { t = "" },
  { t = "Zeichen eingeben", c = "accent", f = "bold" },
  { t = "{ } = ctrl + )" },
  { t = "[ ] = ctrl + (" },
  { t = "; : ' \" = Taste ?! (mehrmals dr\195\188cken, dann enter)" },
  { t = T"\\ = shift + {div}" },
  { t = "" },
  { t = "Suchen", c = "accent", f = "bold" },
  { t = T"Im Men{ue} einfach Buchstaben tippen, z. B. zins." },
  { t = "" },
  { t = "Im Calculator rechnen", c = "accent", f = "bold" },
  { t = T"Neue Seite: doc > Einf{ue}gen > Calculator (oder ctrl + I). Dort den Aufruf eintippen, z. B. %s, dann enter. ctrl + enter liefert die Dezimalzahl." },
  { t = T"Tipp: ctrl + C kopiert im Formular den Aufruf, ctrl + V f{ue}gt ihn im Calculator ein." },
  { t = "" },
  { t = "In anderen Dokumenten verwenden", c = "accent", f = "bold" },
  { t = TXT.noLib, c = "warn", nolib = true },
  { t = T"1. Dieses Dokument im Ordner MyLib speichern: doc > Datei > Speichern unter. Im Dialog shift + tab dr{ue}cken und den Ordner MyLib w{ae}hlen." },
  { t = T"2. doc > Bibliotheken aktualisieren." },
  { t = T"3. Aufruf mit dem Dateinamen davor, z. B. mathe\\%s" },
  { t = "" },
  { t = "Wenn etwas nicht geht", c = "accent", f = "bold" },
  { t = T"Hauptmen{ue} > Selbsttest / Installation > Neu installieren. Danach den Selbsttest starten und den Bericht ansehen." },
}

function Paint.help(gc)
  paintPage(gc, S.help, TXT.helpTitle, TXT.scrollFoot, function()
    local ex = tostring(DATA.funcs[1] and DATA.funcs[1].example or "hilfe()")
    local src = {}
    for i = 1, #HELP do
      local t = HELP[i].t
      if t:find("%%s") then t = string.format(t, ex) end
      -- (the "no library" note only when the installation showed it)
      if not HELP[i].nolib or Inst.noLibrary() then
        src[#src + 1] = { t = t, c = HELP[i].c, f = HELP[i].f }
      end
    end
    return src
  end)
end

function Paint.error(gc)
  local top, bottom = frame(gc, TXT.errTitle, TXT.errFoot)
  local src = {
    { t = TXT.errIntro, c = "bad", f = "bold" },
    { t = TXT.errTell, c = "fg" },
    { t = tostring(S.err and S.err.where or "?") .. ": " .. tostring(S.err and S.err.msg or "?"), c = "fg" },
  }
  drawLines(gc, layoutText(gc, src, S.W), top + 4, bottom, 0)
end

function Paint.all(gc)
  G.font = nil
  S.hits = {}
  local W, H = S.W, S.H
  if not W or W <= 0 or not H or H <= 0 then
    -- guide p.41: size of the script's window (may be 0 before on.resize)
    W = platform.window:width()
    H = platform.window:height()
    if type(W) ~= "number" or W <= 0 then W = 318 end
    if type(H) ~= "number" or H <= 0 then H = 212 end
    S.W, S.H = W, H
  end
  if W < 60 or H < 50 then
    fillRect(gc, C.white, 0, 0, W, H)
    return
  end
  if S.err then
    Paint.error(gc)
    return
  end
  local p = Paint[S.screen] or Paint.boot
  p(gc)
end

-- ----------------------------------------------------------------------------
-- 13. Screens: keys
-- ----------------------------------------------------------------------------
local function moveSel(t, n, d)
  if n < 1 then return end
  local s = (t.sel or 1) + d
  if s < 1 then s = n end
  if s > n then s = 1 end
  t.sel = s
end

local function scrollBy(t, d)
  local s = (t.scroll or 0) + d
  if s > (t.max or 0) then s = t.max or 0 end
  if s < 0 then s = 0 end
  t.scroll = s
end

local function copyText(text, note)
  -- guide p.14
  local ok = pcall(clipboard.addText, text)
  if ok then S.msg = note end
end

-- the characters of an on.charIn / clipboard string that may be typed
-- (complete UTF-8 characters, no control characters)
local function typed(c)
  if type(c) ~= "string" then return "" end
  local ch = U.chars(c)
  local out = {}
  for i = 1, #ch do
    if U.typeable(ch[i]) then out[#out + 1] = ch[i] end
  end
  return table.concat(out)
end

-- a click selects the row under the pointer; on the row that is selected
-- already (or outside the rows) it acts like the enter key.  Returns true
-- when the click only moved the selection.
local function clickRow(t, i)
  if t.sel ~= i then
    t.sel = i
    return true
  end
  return false
end

Screens.boot = {}

Screens.install = {
  esc = function()
    if S.prog.mode == "test" then S.test.cancel = true else S.inst.cancel = true end
  end,
}

Screens.done = {
  enter = function()
    local state = doneState()
    if state == "cancel" then
      Inst.begin(true, true)             -- install what is still missing
    elseif state == "bad" then
      Rep.open("menu")
    else
      S.screen = "menu"
    end
  end,
  esc = function() S.screen = "menu" end,
  up = function() scrollBy(S.done, -1) end,
  down = function() scrollBy(S.done, 1) end,
  copy = function() copyText(Rep.text(), TXT.copiedRep) end,
}

local function menuEnter()
  local items = Guide.menu()
  local it = items[S.menu.sel]
  if not it then return end
  if it.kind == "search" then
    Guide.openSearch("")
  elseif it.kind == "tools" then
    App.openTools()
  elseif it.kind == "help" then
    App.openHelp()
  else
    Guide.openGroup(it)
  end
end

-- a digit in the main menu selects the group with that number; a second
-- digit typed within 1.5 s makes a two-digit number (1, 2 -> group 12)
local function menuDigit(d)
  local M = S.menu
  local items = Guide.menu()
  local function find(id)
    for i = 1, #items do
      if items[i].kind == "group" and items[i].id == id then return i end
    end
    return nil
  end
  local t = now()
  local num = d
  if #M.num == 1 and (not t or not M.numAt or (t >= M.numAt and t - M.numAt <= 1500)) then
    num = M.num .. d
  end
  local idx = find(tonumber(num))
  if not idx and #num > 1 then
    num = d
    idx = find(tonumber(num))
  end
  if idx then
    M.sel, M.num, M.numAt = idx, num, t
    return
  end
  -- no group with this number: is it the first digit of a two-digit number?
  local lo = (tonumber(num) or 0) * 10
  if lo > 0 then
    for i = 1, #items do
      local id = (items[i].kind == "group") and items[i].id or -1
      if id >= lo and id <= lo + 9 then
        M.num, M.numAt = num, t
        return
      end
    end
  end
  M.num = ""
  S.msg = string.format(TXT.menuNoGroup, num)
end

Screens.menu = {
  up = function() moveSel(S.menu, #Guide.menu(), -1) end,
  down = function() moveSel(S.menu, #Guide.menu(), 1) end,
  tab = function() moveSel(S.menu, #Guide.menu(), 1) end,
  backtab = function() moveSel(S.menu, #Guide.menu(), -1) end,
  enter = menuEnter,
  right = menuEnter,
  char = function(c)
    c = U.trim(typed(c))
    if c == "" then return end
    if c:find("^%d$") then
      menuDigit(c)
    else
      Guide.openSearch(U.sub(c, 1, 24))
    end
  end,
  click = function(i) return clickRow(S.menu, i) end,
}

local function listEnter()
  local L = S.list
  local fi = L.items[L.sel]
  if fi then Guide.openForm(fi) end
end

Screens.list = {
  up = function() moveSel(S.list, #S.list.items, -1) end,
  down = function() moveSel(S.list, #S.list.items, 1) end,
  tab = function() moveSel(S.list, #S.list.items, 1) end,
  backtab = function() moveSel(S.list, #S.list.items, -1) end,
  enter = listEnter,
  right = listEnter,
  esc = function() S.screen = "menu" end,
  left = function()
    -- in the search the text is being typed: the left arrow must not leave
    if not S.list.search then S.screen = "menu" end
  end,
  char = function(c)
    c = typed(c)
    if c == "" then return end
    local L = S.list
    if not L.search then
      c = U.trim(c)
      if c ~= "" then Guide.openSearch(U.sub(c, 1, 24)) end
      return
    end
    if U.len(L.filter) < 24 then
      L.filter = U.sub(L.filter .. c, 1, 24)
      Guide.refilter()
    end
  end,
  back = function()
    local L = S.list
    if L.search and L.filter ~= "" then
      L.filter = U.sub(L.filter, 1, -2)
      Guide.refilter()
    end
  end,
  clear = function()
    local L = S.list
    if L.search and L.filter ~= "" then
      L.filter = ""
      Guide.refilter()
    end
  end,
  copy = function()
    local L = S.list
    local f = L.items[L.sel] and DATA.funcs[L.items[L.sel]]
    if f then copyText(tostring(f.example or f.syntax or f.name), TXT.copied) end
  end,
  click = function(i) return clickRow(S.list, i) end,
}

local function formField()
  local F = S.form
  return F and F.fields[F.focus]
end

local function formMove(d)
  local F = S.form
  if not F or #F.fields == 0 then return end
  local s = F.focus + d
  if s < 1 then s = #F.fields end
  if s > #F.fields then s = 1 end
  F.focus = s
  fieldSelect(F.fields[s])               -- a newly focused field: typing replaces its value
end

Screens.form = {
  up = function() formMove(-1) end,
  down = function() formMove(1) end,
  tab = function() formMove(1) end,
  backtab = function() formMove(-1) end,
  enter = function() Guide.submit() end,
  esc = function()
    Guide.saveForm()
    S.screen = (#S.list.items > 0) and "list" or "menu"
  end,
  left = function()
    local f = formField()
    if not f then return end
    if f.sel then
      f.sel = false                      -- keep the value, edit it at its end
    elseif f.caret > 0 then
      f.caret = f.caret - 1
    end
  end,
  right = function()
    local f = formField()
    if not f then return end
    if f.sel then
      f.sel = false
    elseif f.caret < #f.ch then
      f.caret = f.caret + 1
    end
  end,
  char = function(c)
    local f = formField()
    if f and type(c) == "string" then fieldInsert(f, c) end
  end,
  back = function()
    local f = formField()
    if not f then return end
    f.sel = false
    if f.caret > 0 then
      table.remove(f.ch, f.caret)
      f.caret = f.caret - 1
    end
  end,
  del = function()
    local f = formField()
    if not f then return end
    f.sel = false
    if f.caret < #f.ch then table.remove(f.ch, f.caret + 1) end
  end,
  clear = function()
    local f = formField()
    if f then f.ch, f.caret, f.off, f.sel = {}, 0, 0, false end
  end,
  copy = function()
    if S.form then copyText(Guide.compose(S.form, false), TXT.copied) end
  end,
  paste = function()
    local f = formField()
    if not f then return end
    local ok, text = pcall(clipboard.getText)       -- guide p.14
    if ok and type(text) == "string" then
      fieldInsert(f, (text:gsub("[\r\n\t]", " ")))
    end
  end,
  click = function(i)
    local F = S.form
    if F and F.fields[i] then
      if F.focus ~= i then
        F.focus = i
        fieldSelect(F.fields[i])
      else
        F.fields[i].sel = false          -- a click into the field: edit the value
      end
    end
    return true
  end,
}

local function resultBack()
  local R = S.result
  if R and R.busy then
    R.busy = false
    Q.clear()
  end
  if S.form then
    S.screen = "form"
    fieldSelect(formField())             -- back in the form: typing replaces the value
  else
    S.screen = "menu"
  end
end

local function gridView()
  local R = S.result
  local V = R and R.view
  if V and V.kind == "grid" then return V end
  return nil
end

Screens.result = {
  esc = resultBack,
  enter = function()
    if S.result and not S.result.busy then resultBack() end
  end,
  up = function() if S.result then scrollBy(S.result, -1) end end,
  down = function() if S.result then scrollBy(S.result, 1) end end,
  left = function()
    local V = gridView()
    if V and V.paged then
      if (V.col or 1) > 1 then V.col = V.col - 1 end
    elseif S.result then
      scrollBy(S.result, -6)
    end
  end,
  right = function()
    local V = gridView()
    if V and V.paged then
      if V.more then V.col = (V.col or 1) + 1 end
    elseif S.result then
      scrollBy(S.result, 6)
    end
  end,
  tab = function()
    local V = gridView()
    if V and V.rowsA then V.dec = not V.dec end
  end,
  copy = function()
    if S.result then copyText(tostring(S.result.call), TXT.copied) end
  end,
}

Screens.xask = {
  keysOnly = true,                       -- deleting x needs the enter key, not a click
  enter = function() Guide.runAfterDelVar() end,
  esc = function()
    S.xask = nil
    S.result = nil
    S.screen = S.form and "form" or "menu"
  end,
}

local function toolsEnter()
  local sel = S.tools.sel
  if sel == 1 then
    if #DATA.tests > 0 then Test.begin(false) else Rep.open("tools") end
  elseif sel == 2 then
    App.askInstall()                     -- asks first: enter = ja, esc = nein
  else
    Rep.open("tools")
  end
end

Screens.tools = {
  up = function() moveSel(S.tools, #TOOL_ITEMS, -1) end,
  down = function() moveSel(S.tools, #TOOL_ITEMS, 1) end,
  tab = function() moveSel(S.tools, #TOOL_ITEMS, 1) end,
  backtab = function() moveSel(S.tools, #TOOL_ITEMS, -1) end,
  enter = toolsEnter,
  right = toolsEnter,
  esc = function() S.screen = "menu" end,
  left = function() S.screen = "menu" end,
  click = function(i) return clickRow(S.tools, i) end,
}

Screens.confirm = {
  keysOnly = true,                       -- a re-installation needs the enter key, not a click
  enter = function() Inst.begin(false) end,
  esc = function() S.screen = (S.confirm.back == "tools") and "tools" or "menu" end,
}

local function pageKeys(get, back)
  return {
    up = function() scrollBy(get(), -1) end,
    down = function() scrollBy(get(), 1) end,
    left = function() scrollBy(get(), -8) end,
    right = function() scrollBy(get(), 8) end,
    esc = back,
    enter = back,
  }
end

-- where a page returns to: only to a page that can still be shown
local function backTo(b)
  if b == "list" and #S.list.items == 0 then b = "menu" end
  if b == "form" and not S.form then b = "menu" end
  if b == "result" and not (S.result and not S.result.busy) then b = S.form and "form" or "menu" end
  if b == "xask" and not S.xask then b = S.form and "form" or "menu" end
  if b == "info" and not S.info then b = "menu" end
  if b == "list" or b == "form" or b == "result" or b == "xask" or b == "info" or b == "tools" or b == "report"
     or b == "done" then
    S.screen = b
  else
    S.screen = "menu"
  end
end

Screens.report = pageKeys(function() return S.rep end, function()
  local b = S.rep.back
  S.screen = (b == "menu") and "menu" or "tools"
end)
Screens.report.copy = function() copyText(Rep.text(), TXT.copiedRep) end

Screens.help = pageKeys(function() return S.help end, function() backTo(S.help.back) end)

Screens.info = pageKeys(function() return S.info or {} end, function()
  local b = S.info and S.info.back
  if b == "info" or b == "help" then b = "menu" end
  backTo(b)
end)
Screens.info.copy = function()
  local fn = S.info and S.info.fn
  if fn then copyText(tostring(fn.example or fn.syntax or fn.name), TXT.copied) end
end

-- key dispatch --------------------------------------------------------------
local function key(name, arg)
  S.msg = nil
  if S.err then
    if name == "esc" or name == "enter" then App.recover() end
    return
  end
  if S.form then S.form.note = nil end
  if name ~= "char" then S.menu.num = "" end
  local sc = Screens[S.screen]
  local h = sc and sc[name]
  if h then h(arg) end
end

-- runs an event body under pcall, repaints, keeps the timer alive
local function event(name, fn, a, b)
  if fn == key then
    -- a key was pressed: from now on a click means "enter" until the pointer moves
    local Pt = S.ptr
    Pt.moved, Pt.kx, Pt.ky = false, Pt.x, Pt.y
  end
  local ok, err = pcall(fn, a, b)
  if not ok then pcall(App.fail, name, err) end
  refresh()
  local ok2, err2 = pcall(Q.ensure, fn == key)
  if not ok2 then pcall(App.fail, name, err2) end
end

-- on.mouseMove (guide p.25): only remembers that the pointer is in use.
-- No repaint, no work.
local function pointerMoved(x, y)
  if type(x) ~= "number" or type(y) ~= "number" then return end
  local Pt = S.ptr
  Pt.seen = true
  if Pt.kx == nil or math.abs(x - Pt.kx) + math.abs(y - Pt.ky) >= 6 then Pt.moved = true end
  Pt.x, Pt.y = x, y
end

-- on.mouseDown (guide p.25) is also what the click key in the middle of the
-- touchpad sends, and beginners use that key like enter (as in the device's own menus).
--   * keys were used last (the pointer has not moved since): the click is
--     "enter" for the highlighted row, wherever the pointer happens to rest
--   * the pointer was moved (or no on.mouseMove ever arrives on this device):
--     a click on a row that is not highlighted only moves the highlight, a
--     click on the highlighted row or outside the rows is "enter"
-- So a click never opens a row that is not highlighted.  The two questions
-- ("x loeschen?", "neu installieren?") are answered with the keys only.
local function click(x, y)
  if S.err or type(x) ~= "number" or type(y) ~= "number" then return end
  local sc = Screens[S.screen]
  if not sc or sc.keysOnly then return end
  if S.ptr.moved or not S.ptr.seen then
    for i = 1, #S.hits do
      local h = S.hits[i]
      if x >= h[1] and x < h[3] and y >= h[2] and y < h[4] then
        if sc.click then
          S.msg = nil
          if sc.click(h[6]) then return end
        end
        break
      end
    end
  end
  key("enter")
end

local function startUp()
  if S.booted then return end
  S.booted = true
  -- guide p.48: on.copy / on.paste are only delivered when enabled
  pcall(function() toolpalette.enableCopy(true) end)
  pcall(function() toolpalette.enablePaste(true) end)
  Q.push(App.startJob)
  Q.start()
end

-- ----------------------------------------------------------------------------
-- 14. Event handlers (guide chapter 8, p.19-28)
-- ----------------------------------------------------------------------------
function on.construction()                         -- p.22: first event
  event("construction", startUp)
end

function on.resize(w, h)                           -- p.26
  event("resize", function()
    if type(w) == "number" and type(h) == "number" and w > 0 and h > 0 then
      if w ~= S.W or h ~= S.H then resetCaches() end
      S.W, S.H = w, h
    end
    startUp()
  end)
end

function on.activate()                             -- p.20
  event("activate", startUp)
end

function on.getFocus()                             -- p.23-24
  event("getFocus", startUp)
end

function on.paint(gc)                              -- p.26
  S.frames = S.frames + 1
  local ok, err = pcall(Paint.all, gc)
  if not ok then
    if not S.err then S.err = { where = "paint", msg = tostring(err) } end
    local ok2 = pcall(Paint.error, gc)
    if not ok2 then
      pcall(function()
        gc:setColorRGB(255, 255, 255)
        gc:fillRect(0, 0, 318, 212)
        gc:setColorRGB(190, 0, 0)
        gc:setFont("sansserif", "r", 9)
        gc:drawString("MATHE: " .. tostring(err), 2, 2, "top")
      end)
    end
  end
  if not S.booted then pcall(startUp) end
  pcall(Q.ensure, false)
end

function on.timer()                                -- p.28
  Q.dead = false
  local ok, err = pcall(Q.tick)
  if not ok then
    MS.inTimer = false
    Q.inTick = false
    pcall(App.fail, "timer", err)
    pcall(timer.stop)
    Q.timerOn = false
  end
  refresh()
end

function on.enterKey()     event("enterKey", key, "enter") end        -- p.23
function on.returnKey()    event("returnKey", key, "enter") end       -- p.27
function on.escapeKey()    event("escapeKey", key, "esc") end         -- p.23
function on.tabKey()       event("tabKey", key, "tab") end            -- p.28
function on.backtabKey()   event("backtabKey", key, "backtab") end    -- p.21 (signature line)
on.backTabKey = on.backtabKey                                         -- p.21 (spelling of the heading)
function on.arrowUp()      event("arrowUp", key, "up") end            -- p.21
function on.arrowDown()    event("arrowDown", key, "down") end        -- p.20
function on.arrowLeft()    event("arrowLeft", key, "left") end        -- p.21
function on.arrowRight()   event("arrowRight", key, "right") end      -- p.21
function on.backspaceKey() event("backspaceKey", key, "back") end     -- p.21
function on.deleteKey()    event("deleteKey", key, "del") end         -- p.23
function on.clearKey()     event("clearKey", key, "clear") end        -- p.22
function on.charIn(ch)     event("charIn", key, "char", ch) end       -- p.21
function on.copy()         event("copy", key, "copy") end             -- p.22
function on.paste()        event("paste", key, "paste") end           -- p.26
function on.help()         event("help", App.contextHelp) end         -- p.24
function on.mouseDown(x, y) event("mouseDown", click, x, y) end       -- p.25

function on.mouseMove(x, y)                        -- p.25: pointer in use (no repaint)
  pcall(pointerMoved, x, y)
end

function on.save()                                 -- p.27
  local ok, st = pcall(App.saveState)
  if ok and type(st) == "table" then return st end
  return { fmt = 0 }
end

function on.restore(state)                         -- p.26-27: no math.eval here
  local ok = pcall(function()
    if type(state) ~= "table" then return end
    S.saved = state
    if S.started and S.screen == "menu" and not Q.pending() then App.applySaved() end
  end)
  if not ok then S.saved = nil end
end

-- tool palette = the menu key of the handheld (guide p.47)
local function paletteItem(fn)
  return function() event("menu", fn) end
end

pcall(function()
  toolpalette.register({
    { "MATHE",
      { TXT.pMenu, paletteItem(function() S.msg = nil; S.err = nil; App.goMenu() end) },
      { TXT.pSearch, paletteItem(function() if not App.busy() then Guide.openSearch("") end end) },
      { TXT.pHelp, paletteItem(App.openHelp) },
      { TXT.pInfo, paletteItem(function()
          if not App.busy() and S.screen ~= "info" and not Guide.openInfo() then App.openHelp() end
        end) },
    },
    { TXT.pBox2,
      { TXT.pTest, paletteItem(function()
          if not App.busy() and #DATA.tests > 0 then Test.begin(false) end
        end) },
      { TXT.pInstall, paletteItem(App.askInstall) },
      { TXT.pReport, paletteItem(function() if not App.busy() then Rep.open("menu") end end) },
    },
  })
end)

-- guide p.41: keeps the system error dialog away; the error is painted instead
pcall(function()
  platform.registerErrorHandler(function(line, message)
    S.err = { where = "Zeile " .. tostring(line), msg = tostring(message) }
    refresh()
    return true
  end)
end)

-- access for the PC test harness (tools/lua_harness); unused on the handheld
APP = {
  U = U, P = P, MS = MS, Q = Q, S = S, G = G, TXT = TXT, T = T, ERR = ERR,
  App = App, Inst = Inst, Test = Test, Guide = Guide, Rep = Rep, Screens = Screens,
  fieldText = fieldText, newField = newField, ASCII_UI = ASCII_UI,
}
