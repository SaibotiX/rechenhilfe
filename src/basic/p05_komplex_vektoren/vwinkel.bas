## name: vwinkel
## gruppe: 10
## syntax: vwinkel(a,b)
## kurz: Winkel φ zwischen zwei Vektoren in Grad (0° bis 180°)
## param: a | Vektor als Liste, z. B. {1,2,2} | {1,2,2}
## param: b | Vektor als Liste, z. B. {3,4,0} | {3,4,0}
## beispiel: vwinkel({1,2,2},{3,4,0})
## hinweis: Ist a·b bzw. a×b bis auf Rundungsfehler (relativ 10^-12) null, ist φ genau 90° bzw. 0° oder 180°
Define LibPub vwinkel(zza,zzb)=Func
©vwinkel(a,b): Winkel φ zwischen a und b in Grad, cos φ = a·b/(|a|·|b|)
Local zzmo,zzd,zzi,zzj,zzu,zzv,zzn,zzba,zzbb,zzs,zzp,zzc,zzq,zzt
zzmo:=setMode(2,2)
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
zzn:=dim(zzu)
zzba:=sum(zzu^2)
zzbb:=sum(zzv^2)
zzq:=approx(zzba+zzbb)
If getType(zzq)/="NUM" Then
Return "Fehler: die Komponenten müssen Zahlen sein"
EndIf
If zzba=0 or zzbb=0 Then
Return "Fehler: für den Nullvektor ist kein Winkel definiert"
EndIf
zzs:=sum(zzu*zzv)
zzt:=10^(0-12)*abs(approx(sqrt(zzba*zzbb)))
zzp:=true
For zzi,1,zzn-1
For zzj,zzi+1,zzn
If abs(approx(zzu[zzi]*zzv[zzj]-zzu[zzj]*zzv[zzi]))>zzt Then
zzp:=false
EndIf
EndFor
EndFor
zzc:=zzs/sqrt(zzba*zzbb)
zzq:=approx(zzc)
If zzq>=1 Then
Return 0
ElseIf zzq<=0-1 Then
Return 180
ElseIf abs(approx(zzs))<=zzt Then
Return 90
ElseIf zzp Then
If zzq>0 Then
Return 0
EndIf
Return 180
EndIf
Return approx(arccos(zzc))
EndFunc
