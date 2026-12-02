## name: ableitung
## gruppe: 16
## syntax: ableitung(f,x)
## kurz: 1. Ableitung f' von f nach x (rechnet im Bogenmaß)
## param: f | Funktionsterm, z. B. x^2*sin(x) | x^2*sin(x)
## param: x | Variable, nach der abgeleitet wird | x
## beispiel: ableitung(x^2*sin(x),x)
## hinweis: Winkelfunktionen werden immer im Bogenmaß abgeleitet: sin(x)' = cos(x).
Define LibPub ableitung(zzf,zzv)=Func
©ableitung(f,x): 1. Ableitung von f nach x (Bogenmaß)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return derivative(zzf,zzv)
EndFunc
