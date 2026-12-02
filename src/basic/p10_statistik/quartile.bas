## name: quartile
## gruppe: 18
## syntax: quartile(liste)
## kurz: Quartile q1, q2 (Median), q3: Schuldefinition und Hälften-Methode
## param: liste | Daten als Liste | {4,8,15,16,23,42,7,9,12}
## beispiel: quartile({4,8,15,16,23,42,7,9,12})
## hinweis: Hälften = Median der unteren/oberen Hälfte ohne Median. erlaubt ab/bis = alle Werte, die die Schuldefinition erfüllen
Define LibPub quartile(zzl)=Func
©quartile(liste): q1, Median, q3 (Schuldefinition) und q1, q3 (Hälften)
Local zzmo,zzn,zzs,zzi,zzj,zzm,zzt,zzv,zzb,zzc,zzd,zze,zzf,zzg,zzh,zzk,zzo,zzp,zzq,zzr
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
zzo:=zzs[zzi]
zzp:=zzs[zzi+1]
zzi:=3*zzn/4
zzq:=zzs[zzi]
zzr:=zzs[zzi+1]
Else
zzo:=zzs[ceiling(zzn/4)]
zzp:=zzo
zzq:=zzs[ceiling(3*zzn/4)]
zzr:=zzq
EndIf
zzc:=zzo+(zzp-zzo)/2
zzd:=zzq+(zzr-zzq)/2
zzh:=floor(zzn/2)
zzi:=floor((zzh+1)/2)
zzj:=ceiling((zzh+1)/2)
zze:=zzs[zzi]+(zzs[zzj]-zzs[zzi])/2
zzk:=zzn-zzh
zzf:=zzs[zzk+zzi]+(zzs[zzk+zzj]-zzs[zzk+zzi])/2
Return ["Quartil q1",zzc;"Median q2",zzb;"Quartil q3",zzd;"q1 (Hälften)",zze;"q3 (Hälften)",zzf;"q1 erlaubt ab",zzo;"q1 erlaubt bis",zzp;"q3 erlaubt ab",zzq;"q3 erlaubt bis",zzr]
EndFunc
