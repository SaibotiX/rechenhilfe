## name: ableitung2
## gruppe: 16
## syntax: ableitung2(f,x)
## kurz: 2. Ableitung f'' von f nach x (rechnet im Bogenmaß)
## param: f | Funktionsterm, z. B. x^3-6*x^2+9*x+2 | x^3-6*x^2+9*x+2
## param: x | Variable, nach der abgeleitet wird | x
## beispiel: ableitung2(x^3-6*x^2+9*x+2,x)
## hinweis: Winkelfunktionen werden immer im Bogenmaß abgeleitet.
Define LibPub ableitung2(zzf,zzv)=Func
©ableitung2(f,x): 2. Ableitung von f nach x (Bogenmaß)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return derivative(zzf,zzv,2)
EndFunc
