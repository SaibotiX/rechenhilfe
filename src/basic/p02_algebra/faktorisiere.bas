## name: faktorisiere
## gruppe: 3
## syntax: faktorisiere(t)
## kurz: Zerlegt einen Term in Faktoren (herausheben, binomische Formeln)
## param: t | Term, z. B. x^2-5*x+6 | x^2-5*x+6
## beispiel: faktorisiere(x^2-5*x+6)
## hinweis: Ganze Zahlen werden in Primfaktoren zerlegt. Faktoren mit Wurzeln liefert linearfaktoren(t,v).
Define LibPub faktorisiere(zzt)=Func
©faktorisiere(t): zerlegt den Term t in Faktoren (Zahl: Primfaktoren)
Local zzq
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
If fPart(zzq)/=0 Then
Return zzt
EndIf
EndIf
Return factor(zzt)
EndFunc
