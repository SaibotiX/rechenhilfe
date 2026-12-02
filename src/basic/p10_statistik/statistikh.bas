## name: statistikh
## gruppe: 18
## syntax: statistikh(werte,H)
## kurz: Kennzahlen einer Häufigkeitstabelle: Werte x mit Häufigkeiten H
## param: werte | Werte x als Liste | {1,2,3,4,5}
## param: H | absolute Häufigkeiten H (ganze Zahlen) | {3,7,10,6,4}
## beispiel: statistikh({1,2,3,4,5},{3,7,10,6,4})
## hinweis: n = Summe der H. s mit Teiler n (eingebaut: σx), s(n-1) mit Teiler n-1 (eingebaut: sx). Quartile nach der Schuldefinition
Define LibPub statistikh(zzw,zzh)=Func
©statistikh(werte,H): Kennzahlen für Werte mit absoluten Häufigkeiten H
Local zzmo,zzk,zzn,zzi,zzj,zzm,zzt,zzv,zzp,zzo,zzc,zza,zzg,zzb,zzy,zzz,zzf,zzx,zzr,zzq,zze,zzs,zzl,zzu,zzd
zzmo:=setMode(5,2)
If getType(zzw)="NUM" Then
Return "Fehler: die Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzk:=dim(zzw)
If getType(zzk)/="NUM" Then
Return "Fehler: die Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If getType(zzh)="NUM" Then
Return "Fehler: die Häufigkeiten H müssen eine Liste sein, z. B. {3,7,10}"
EndIf
zzn:=dim(zzh)
If getType(zzn)/="NUM" Then
Return "Fehler: die Häufigkeiten H müssen eine Liste sein, z. B. {3,7,10}"
EndIf
If zzn/=zzk Then
Return "Fehler: Werte und Häufigkeiten H müssen gleich lang sein"
EndIf
If zzk<1 Then
Return "Fehler: die Listen sind leer"
EndIf
For zzi,1,zzk
zzv:=approx(zzw[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Werte dürfen nur reelle Zahlen enthalten"
EndIf
zzv:=approx(zzh[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen"
ElseIf imag(zzv)/=0 Then
Return "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen"
ElseIf zzv<0 Then
Return "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen"
ElseIf zzv/=floor(zzv) Then
Return "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen"
EndIf
EndFor
zzn:=sum(zzh)
If zzn<2 Then
Return "Fehler: die Summe der Häufigkeiten n muss mindestens 2 sein"
EndIf
zzx:=zzw
zzc:=zzh
If zzk>1 Then
For zzi,1,zzk-1
zzm:=zzi
For zzj,zzi+1,zzk
If zzx[zzj]<zzx[zzm] Then
zzm:=zzj
EndIf
EndFor
zzt:=zzx[zzi]
zzx[zzi]:=zzx[zzm]
zzx[zzm]:=zzt
zzt:=zzc[zzi]
zzc[zzi]:=zzc[zzm]
zzc[zzm]:=zzt
EndFor
EndIf
If mod(zzn,4)=0 Then
zzp:={1,zzn,floor((zzn+1)/2),ceiling((zzn+1)/2),zzn/4,zzn/4+1,3*zzn/4,3*zzn/4+1}
Else
zzp:={1,zzn,floor((zzn+1)/2),ceiling((zzn+1)/2),ceiling(zzn/4),ceiling(zzn/4),ceiling(3*zzn/4),ceiling(3*zzn/4)}
EndIf
zzo:=newList(8)
For zzj,1,8
zzt:=0
zzi:=0
While zzt<zzp[zzj]
zzi:=zzi+1
zzt:=zzt+zzc[zzi]
EndWhile
zzo[zzj]:=zzx[zzi]
EndFor
zza:=sum(zzx*zzc)/zzn
zzg:=1
For zzi,1,zzk
If zzc[zzi]>0 Then
If zzx[zzi]<=0 Then
zzg:="nur wenn alle Werte > 0"
EndIf
EndIf
EndFor
If getType(zzg)="NUM" Then
For zzi,1,zzk
If zzc[zzi]>0 Then
zzg:=zzg*zzx[zzi]^(zzc[zzi]/zzn)
EndIf
EndFor
EndIf
zzb:=zzo[3]+(zzo[4]-zzo[3])/2
zzy:=zzo[5]+(zzo[6]-zzo[5])/2
zzz:=zzo[7]+(zzo[8]-zzo[7])/2
zzf:=zzo[1]
zzm:=zzo[2]
zzr:=zzm-zzf
zzq:=zzz-zzy
zze:=sum((zzx-zza)^2*zzc)
zzs:=zze/zzn
zzl:=sqrt(zzs)
zzu:=zze/(zzn-1)
zzd:=sqrt(zzu)
Return ["n",zzn;"arithm. Mittel",zza;"geom. Mittel",zzg;"Median",zzb;"Quartil q1",zzy;"Quartil q3",zzz;"Minimum",zzf;"Maximum",zzm;"Spannweite",zzr;"Quartilsabstand",zzq;"Varianz s²",zzs;"Std.abw. s",zzl;"Varianz s²(n-1)",zzu;"Std.abw. s(n-1)",zzd]
EndFunc
