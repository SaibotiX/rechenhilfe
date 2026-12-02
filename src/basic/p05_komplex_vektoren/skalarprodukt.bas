## name: skalarprodukt
## gruppe: 10
## syntax: skalarprodukt(a,b)
## kurz: Skalarprodukt a·b = a1·b1 + a2·b2 + ...
## param: a | Vektor als Liste, z. B. {1,2,3} | {1,2,3}
## param: b | Vektor als Liste, z. B. {4,-5,6} | {4,-5,6}
## beispiel: skalarprodukt({1,2,3},{4,-5,6})
Define LibPub skalarprodukt(zza,zzb)=Func
©skalarprodukt(a,b): Skalarprodukt a·b = a1·b1 + a2·b2 + ...
Local zzd,zzi,zzj,zzu,zzv
If left(string(zza),1)/="{" and left(string(zza),1)/="[" Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
zzu:=zza
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zza[zzi,zzj]
EndFor
EndFor
EndIf
If left(string(zzb),1)/="{" and left(string(zzb),1)/="[" Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zzb)
If getType(zzd)="NUM" Then
zzv:=zzb
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzv:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzv[zzi+zzj-1]:=zzb[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=dim(zzv) Then
Return "Fehler: a und b müssen gleich viele Komponenten haben"
EndIf
Return sum(zzu*zzv)
EndFunc
