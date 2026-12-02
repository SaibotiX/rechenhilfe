## name: boxplot
## gruppe: 18
## syntax: boxplot(liste)
## kurz: Fünf Kennzahlen für den Boxplot: Minimum, q1, Median, q3, Maximum
## param: liste | Daten als Liste | {12,15,11,18,14,16,19,13}
## beispiel: boxplot({12,15,11,18,14,16,19,13})
## hinweis: Quartile nach der Schuldefinition (wie quartile); Box von q1 bis q3, Antennen bis Minimum und Maximum
Define LibPub boxplot(zzl)=Func
©boxplot(liste): Minimum, q1, Median, q3, Maximum (Quartile: Schuldefinition)
Local zzmo,zzn,zzs,zzi,zzj,zzm,zzt,zzv,zzb,zzc,zzd,zzf,zzh
zzmo:=setMode(5,2)
If getType(zzl)="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzn:=dim(zzl)
If getType(zzn)/="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If zzn<2 Then
Return "Fehler: mindestens 2 Werte nötig"
EndIf
zzs:=zzl
For zzi,1,zzn
zzv:=approx(zzs[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
EndIf
EndFor
For zzi,1,zzn-1
zzm:=zzi
For zzj,zzi+1,zzn
If zzs[zzj]<zzs[zzm] Then
zzm:=zzj
EndIf
EndFor
zzt:=zzs[zzi]
zzs[zzi]:=zzs[zzm]
zzs[zzm]:=zzt
EndFor
zzi:=floor((zzn+1)/2)
zzj:=ceiling((zzn+1)/2)
zzb:=zzs[zzi]+(zzs[zzj]-zzs[zzi])/2
If mod(zzn,4)=0 Then
zzi:=zzn/4
zzc:=zzs[zzi]+(zzs[zzi+1]-zzs[zzi])/2
zzi:=3*zzn/4
zzd:=zzs[zzi]+(zzs[zzi+1]-zzs[zzi])/2
Else
zzc:=zzs[ceiling(zzn/4)]
zzd:=zzs[ceiling(3*zzn/4)]
EndIf
zzf:=zzs[1]
zzh:=zzs[zzn]
Return ["Minimum",zzf;"Quartil q1",zzc;"Median",zzb;"Quartil q3",zzd;"Maximum",zzh]
EndFunc
