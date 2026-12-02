## name: ableitungn
## gruppe: 16
## syntax: ableitungn(f,x,n)
## kurz: n-te Ableitung von f nach x (rechnet im Bogenmaß)
## param: f | Funktionsterm, z. B. x^5-2*x^3 | x^5-2*x^3
## param: x | Variable, nach der abgeleitet wird | x
## param: n | Ordnung der Ableitung (ganze Zahl 0, 1, 2, ...) | 3
## beispiel: ableitungn(x^5-2*x^3,x,3)
## hinweis: n = 0 liefert f selbst. Winkelfunktionen werden im Bogenmaß abgeleitet.
Define LibPub ableitungn(zzf,zzv,zzn)=Func
©ableitungn(f,x,n): n-te Ableitung von f nach x (Bogenmaß)
Local zzmo,zzq,zzk
zzmo:=setMode(2,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zzn)
If getType(zzq)/="NUM" Then
Return "Fehler: n muss eine ganze Zahl 0, 1, 2, ... sein"
EndIf
If zzq<0 or fPart(zzq)/=0 Then
Return "Fehler: n muss eine ganze Zahl 0, 1, 2, ... sein"
EndIf
zzk:=exact(round(zzq,0))
Return derivative(zzf,zzv,zzk)
EndFunc
