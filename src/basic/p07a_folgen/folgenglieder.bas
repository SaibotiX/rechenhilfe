## name: folgenglieder
## gruppe: 13
## syntax: folgenglieder(t,n,n1,n2)
## kurz: Liste der Glieder einer Folge mit explizitem Gesetz t(n), n = n1…n2
## param: t | explizites Gesetz, z. B. 2^n oder 3+(n-1)*4 | 2^n
## param: n | Variable des Gesetzes (Symbol ohne gespeicherten Wert) | n
## param: n1 | erste Nummer (ganze Zahl) | 0
## param: n2 | letzte Nummer (ganze Zahl ≥ n1) | 7
## beispiel: folgenglieder(2^n,n,0,7)
## hinweis: Exakt, wenn t exakt ist; mit Dezimalzahlen im Gesetz dezimal. Rechnet im Bogenmaß
Define LibPub folgenglieder(zzt,zzv,zzn1,zzn2)=Func
©folgenglieder(t,n,n1,n2): Glieder t(n) für n = n1 bis n2 als Liste
Local zzmo,zzh,zzw
zzmo:=setMode(2,1)
zzh:=approx(zzn1)
zzw:=approx(zzn2)
If getType(zzh)/="NUM" or getType(zzw)/="NUM" Then
Return "Fehler: n1 und n2 müssen ganze Zahlen sein"
EndIf
If fPart(zzh)/=0 or fPart(zzw)/=0 Then
Return "Fehler: n1 und n2 müssen ganze Zahlen sein"
EndIf
If zzw<zzh Then
Return "Fehler: n2 muss mindestens so groß wie n1 sein"
EndIf
Return seq(zzt,zzv,zzn1,zzn2)
EndFunc
