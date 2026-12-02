## name: barwertsumme
## gruppe: 21
## syntax: barwertsumme(Z,t,i)
## kurz: Summe der Barwerte von Einzelzahlungen Z zu den Zeitpunkten t
## param: Z | Zahlungen als Liste | {10000,8000,6000}
## param: t | Zeitpunkte in Jahren ab heute als Liste (0 = heute) | {0,2,4}
## param: i | Kalkulationszinssatz (0.055 = 5.5 %) | 0.055
## beispiel: barwertsumme({10000,8000,6000},{0,2,4},0.055)
## hinweis: Einzelne Barwerte: barwerttabelle. Raten (Renten): rente bzw. rentenbarwert
Define LibPub barwertsumme(zzz,zzt,zzi)=Func
©barwertsumme(Z,t,i): Summe der Barwerte Z·(1+i)^(−t)
Local zzmo,zzj,zzs
zzmo:=setMode(5,2)
If getType(zzz)="NUM" Then
Return "Fehler: Z und t als Listen eingeben, z. B. {10000,8000} und {0,2}"
EndIf
If getType(zzt)="NUM" Then
Return "Fehler: Z und t als Listen eingeben, z. B. {10000,8000} und {0,2}"
EndIf
If dim(zzz)/=dim(zzt) Then
Return "Fehler: Z und t müssen gleich viele Einträge haben"
EndIf
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 5.5 % = 0.055)"
EndIf
zzs:=0
For zzj,1,dim(zzz)
zzs:=zzs+zzz[zzj]*(1+zzi)^(0-zzt[zzj])
EndFor
Return zzs
EndFunc
