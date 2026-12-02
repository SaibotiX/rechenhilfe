## name: statistik
## gruppe: 18
## syntax: statistik(liste)
## kurz: Kennzahlen einer Datenliste: Mittel, Median, Quartile, s², s
## param: liste | Daten als Liste, z. B. {4,8,15,16,23,42,7,9,12} | {4,8,15,16,23,42,7,9,12}
## beispiel: statistik({4,8,15,16,23,42,7,9,12})
## hinweis: s und s² mit Teiler n (eingebaut: σx), s(n-1) mit Teiler n-1 (eingebaut: sx). Quartile nach der Schuldefinition
Define LibPub statistik(zzl)=Func
©statistik(liste): Mittel, Median, Quartile, Spannweite, s², s, s(n-1)
Local zzmo,zzn,zzs,zzi,zzj,zzm,zzt,zza,zzb,zzc,zzd,zzf,zzg,zzh,zzk,zzq,zze,zzv,zzw,zzu,zzz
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
zza:=sum(zzs)/zzn
If zzs[1]>0 Then
zzg:=product(zzs^(1/zzn))
Else
zzg:="nur wenn alle Werte > 0"
EndIf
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
zzk:=zzh-zzf
zzq:=zzd-zzc
zze:=sum((zzs-zza)^2)
zzv:=zze/zzn
zzw:=sqrt(zzv)
zzu:=zze/(zzn-1)
zzz:=sqrt(zzu)
Return ["n",zzn;"arithm. Mittel",zza;"geom. Mittel",zzg;"Median",zzb;"Quartil q1",zzc;"Quartil q3",zzd;"Minimum",zzf;"Maximum",zzh;"Spannweite",zzk;"Quartilsabstand",zzq;"Varianz s²",zzv;"Std.abw. s",zzw;"Varianz s²(n-1)",zzu;"Std.abw. s(n-1)",zzz]
EndFunc
