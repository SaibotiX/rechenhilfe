## name: relhaeufigkeit
## gruppe: 18
## syntax: relhaeufigkeit(H)
## kurz: Relative Häufigkeiten h = H/n aus den absoluten Häufigkeiten H
## param: H | absolute Häufigkeiten als Liste | {3,7,10,6,4}
## beispiel: relhaeufigkeit({3,7,10,6,4})
## hinweis: n = Summe der H. Ergebnis als Dezimalzahlen; mal 100 ergibt Prozent
Define LibPub relhaeufigkeit(zzh)=Func
©relhaeufigkeit(H): Liste der relativen Häufigkeiten h = H/n
Local zzmo,zzk,zzi,zzv,zzn
zzmo:=setMode(5,2)
If getType(zzh)="NUM" Then
Return "Fehler: H muss eine Liste sein, z. B. {3,7,10}"
EndIf
zzk:=dim(zzh)
If getType(zzk)/="NUM" Then
Return "Fehler: H muss eine Liste sein, z. B. {3,7,10}"
EndIf
If zzk<1 Then
Return "Fehler: die Liste ist leer"
EndIf
For zzi,1,zzk
zzv:=approx(zzh[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: H darf nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: H darf nur reelle Zahlen enthalten"
ElseIf zzv<0 Then
Return "Fehler: Häufigkeiten dürfen nicht negativ sein"
EndIf
EndFor
zzn:=sum(zzh)
If zzn=0 Then
Return "Fehler: die Summe n der Häufigkeiten ist 0"
EndIf
Return zzh/zzn
EndFunc
