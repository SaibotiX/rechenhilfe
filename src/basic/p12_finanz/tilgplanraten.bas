## name: tilgplanraten
## gruppe: 21
## syntax: tilgplanraten(K0,i,n)
## kurz: Tilgungsplan Ratentilgung (gleich hohe Tilgung K0/n) für n Perioden
## param: K0 | Kreditbetrag | 10000
## param: i | Zinssatz pro Periode (0.05 = 5 %) | 0.05
## param: n | Anzahl der Perioden (ganze Zahl, höchstens 600) | 4
## beispiel: tilgplanraten(10000,0.05,4)
## spalten: Jahr | Zinsen | Tilgung | Annuität | Restschuld
## hinweis: Ungerundet. Tilgung immer K0/n, Annuität = Zinsen + Tilgung (wird kleiner)
Define LibPub tilgplanraten(zzk0,zzi,zzn)=Func
©tilgplanraten(K0,i,n): Ratentilgung Jahr|Zinsen|Tilgung|Annuität|Rest
Local zzmo,zzt,zzk,zzz,zzm,zzj
zzmo:=setMode(5,2)
If zzk0<=0 Then
Return "Fehler: der Kreditbetrag K0 muss größer als 0 sein"
EndIf
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 5 % = 0.05)"
EndIf
If zzn<1 Then
Return "Fehler: n muss eine ganze Zahl von 1 bis 600 sein"
EndIf
If zzn>600 Then
Return "Fehler: n muss eine ganze Zahl von 1 bis 600 sein"
EndIf
If fPart(zzn)/=0 Then
Return "Fehler: n muss eine ganze Zahl von 1 bis 600 sein"
EndIf
zzt:=zzk0/zzn
zzk:=zzk0
zzz:=zzk*zzi
If zzn=1 Then
zzk:=0
Else
zzk:=zzk-zzt
EndIf
zzm:=[1,zzz,zzt,zzz+zzt,zzk]
For zzj,2,zzn
zzz:=zzk*zzi
If zzj=zzn Then
zzk:=0
Else
zzk:=zzk-zzt
EndIf
zzm:=colAugment(zzm,[zzj,zzz,zzt,zzz+zzt,zzk])
EndFor
Return zzm
EndFunc
