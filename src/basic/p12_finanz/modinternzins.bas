## name: modinternzins
## gruppe: 22
## syntax: modinternzins(A0,R,iw)
## kurz: Modifizierter interner Zinssatz: A0·(1+imod)^n = E
## param: A0 | Anschaffungskosten (größer als 0) | 80000
## param: R | Rückflüsse R1, R2, …, Rn der Jahre 1 bis n als Liste | {30000,35000,40000}
## param: iw | Wiederveranlagungszinssatz (0.05 = 5 %) | 0.05
## beispiel: modinternzins(80000,{30000,35000,40000},0.05)
## hinweis: E=R1·(1+iw)^(n−1)+…+Rn. Alle Rt werden mit iw aufgezinst (auch negative)
Define LibPub modinternzins(zza0,zzr,zziw)=Func
©modinternzins(A0,R,iw): Endwert E und imod=(E/A0)^(1/n)−1
Local zzmo,zzn,zzj,zze
zzmo:=setMode(5,2)
If getType(zzr)="NUM" Then
Return "Fehler: die Rückflüsse R als Liste eingeben, z. B. {30000,35000,40000}"
EndIf
If zza0<=0 Then
Return "Fehler: die Anschaffungskosten A0 müssen größer als 0 sein"
EndIf
If zziw<=0-1 Then
Return "Fehler: iw muss größer als −1 sein (Zinssatz als Dezimalzahl, 5 % = 0.05)"
EndIf
zzn:=dim(zzr)
zze:=0
For zzj,1,zzn
zze:=zze+zzr[zzj]*(1+zziw)^(zzn-zzj)
EndFor
If zze<=0 Then
Return "Fehler: der Endwert E der Rückflüsse ist nicht größer als 0 – imod existiert nicht"
EndIf
Return ["Endwert E",zze;"i_mod",(zze/zza0)^(1/zzn)-1;"Nutzungsdauer n",zzn]
EndFunc
