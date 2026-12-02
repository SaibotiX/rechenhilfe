## name: vorsilben
## gruppe: 2
## syntax: vorsilben()
## kurz: Tabelle aller Vorsilben: Zeichen, Name und Zehnerpotenz
## beispiel: vorsilben()
## hinweis: Spalten: Zeichen, Name, Faktor als Zehnerpotenz (Kilo = 10^3 = 1000)
Define LibPub vorsilben()=Func
©vorsilben(): Tabelle der Vorsilben (Zeichen, Name, Zehnerpotenz)
Return ["T","Tera","10^12";"G","Giga","10^9";"M","Mega","10^6";"k","Kilo","10^3";"h","Hekto","10^2";"da","Deka","10^1";"d","Dezi","10^-1";"c","Zenti","10^-2";"m","Milli","10^-3";"μ","Mikro","10^-6";"n","Nano","10^-9";"p","Pico","10^-12"]
EndFunc
