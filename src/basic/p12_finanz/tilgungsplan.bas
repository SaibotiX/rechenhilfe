## name: tilgungsplan
## gruppe: 21
## syntax: tilgungsplan(K0,i,n)
## kurz: Tilgungsplan Annuitätentilgung (gleich hohe Raten) für n Perioden
## param: K0 | Kreditbetrag | 10000
## param: i | Zinssatz pro Periode (0.05 = 5 %) | 0.05
## param: n | Anzahl der Perioden (ganze Zahl, höchstens 600) | 4
## beispiel: tilgungsplan(10000,0.05,4)
## spalten: Jahr | Zinsen | Tilgung | Annuität | Restschuld
## hinweis: Ungerundet. Zinsen = Restschuld vorher · i, Tilgung = Annuität − Zinsen
Define LibPub tilgungsplan(zzk0,zzi,zzn)=Func
©tilgungsplan(K0,i,n): Annuitätentilgung Jahr|Zinsen|Tilgung|Annuität|Rest
Local zzmo,zzq,zza,zzk,zzz,zzt,zzm,zzj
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
If zzi=0 Then
zza:=zzk0/zzn
Else
zzq:=1+zzi
zza:=zzk0*zzq^zzn*(zzq-1)/(zzq^zzn-1)
EndIf
zzk:=zzk0
zzz:=zzk*zzi
If zzn=1 Then
zzt:=zzk
Else
zzt:=zza-zzz
EndIf
zzk:=zzk-zzt
zzm:=[1,zzz,zzt,zzz+zzt,zzk]
For zzj,2,zzn
zzz:=zzk*zzi
If zzj=zzn Then
zzt:=zzk
Else
zzt:=zza-zzz
EndIf
zzk:=zzk-zzt
zzm:=colAugment(zzm,[zzj,zzz,zzt,zzz+zzt,zzk])
EndFor
Return zzm
EndFunc
