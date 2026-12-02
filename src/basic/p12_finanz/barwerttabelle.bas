## name: barwerttabelle
## gruppe: 21
## syntax: barwerttabelle(Z,t,i)
## kurz: Tabelle: Jahr, Zahlung, Barwert für jede Einzelzahlung
## param: Z | Zahlungen als Liste | {10000,8000,6000}
## param: t | Zeitpunkte in Jahren ab heute als Liste (0 = heute) | {0,2,4}
## param: i | Kalkulationszinssatz (0.055 = 5.5 %) | 0.055
## beispiel: barwerttabelle({10000,8000,6000},{0,2,4},0.055)
## spalten: Jahr | Zahlung | Barwert
## hinweis: Eine Zeile pro Zahlung. Die Summe der Barwerte liefert barwertsumme
Define LibPub barwerttabelle(zzz,zzt,zzi)=Func
©barwerttabelle(Z,t,i): Jahr | Zahlung | Barwert Z·(1+i)^(−t)
Local zzmo,zzj,zzm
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
zzm:=[zzt[1],zzz[1],zzz[1]*(1+zzi)^(0-zzt[1])]
For zzj,2,dim(zzz)
zzm:=colAugment(zzm,[zzt[zzj],zzz[zzj],zzz[zzj]*(1+zzi)^(0-zzt[zzj])])
EndFor
Return zzm
EndFunc
