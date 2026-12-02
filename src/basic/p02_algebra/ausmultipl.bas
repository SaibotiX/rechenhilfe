## name: ausmultipl
## gruppe: 3
## syntax: ausmultipl(t)
## kurz: Multipliziert einen Term aus (löst alle Klammern auf)
## param: t | Term mit Klammern, z. B. (2*x+3)^2 | (2*x+3)^2
## beispiel: ausmultipl((2*x+3)^2)
## hinweis: Bruchterme werden dabei in Teilbrüche zerlegt.
Define LibPub ausmultipl(zzt)=Func
©ausmultipl(t): multipliziert den Term t aus (löst die Klammern auf)
Return expand(zzt)
EndFunc
