## name: bewegung
## gruppe: 24
## syntax: bewegung(s,t)
## kurz: Weg-Zeit-Funktion s(t): v(t)=s'(t), a(t)=s''(t) (Bogenmaß)
## param: s | Weg-Zeit-Funktion s(t), z. B. t^3-6*t^2+9*t | t^3-6*t^2+9*t
## param: t | Zeitvariable | t
## beispiel: bewegung(t^3-6*t^2+9*t,t)
## hinweis: Wert zur Zeit t=2: tb:=bewegung(s,t), dann tb[2,2]|t=2 (v) bzw. tb[3,2]|t=2 (a). Winkelfunktionen im Bogenmaß.
Define LibPub bewegung(zzs,zzt)=Func
©bewegung(s,t): Geschwindigkeit v=s' und Beschleunigung a=s'' (Bogenmaß)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
Return "Fehler: als Zeitvariable z. B. t angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return ["s(t)",zzs;"v(t) = s'(t)",derivative(zzs,zzt);"a(t) = s''(t)",derivative(zzs,zzt,2)]
EndFunc
