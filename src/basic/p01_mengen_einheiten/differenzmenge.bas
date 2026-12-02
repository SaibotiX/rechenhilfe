## name: differenzmenge
## gruppe: 1
## syntax: differenzmenge(A,B)
## kurz: Differenzmenge A ohne B: Elemente von A, die nicht in B liegen
## param: A | erste Menge als Liste | {1,2,3,4,5}
## param: B | zweite Menge als Liste (wird weggenommen) | {4,5,6,7}
## beispiel: differenzmenge({1,2,3,4,5},{4,5,6,7})
## hinweis: Ergebnis {} bedeutet leere Menge (jedes Element von A liegt auch in B)
Define LibPub differenzmenge(zza,zzb)=Func
©differenzmenge(A,B): Differenzmenge A ohne B (Mengen als Listen)
Local zzi,zzj,zzn,zzp,zzq,zzpn,zzf,zzr
zzn:=0
zzr:={0}
For zzi,1,dim(zza)
zzp:=zza[zzi]
zzpn:=0
If getType(zzp)="NUM" Then
zzpn:=1
EndIf
zzf:=1
For zzj,1,dim(zzb)
zzq:=zzb[zzj]
If zzpn=1 and getType(zzq)="NUM" Then
If zzp=zzq Then
zzf:=0
EndIf
ElseIf string(zzp)=string(zzq) Then
zzf:=0
EndIf
EndFor
For zzj,1,zzn
zzq:=zzr[zzj]
If zzpn=1 and getType(zzq)="NUM" Then
If zzp=zzq Then
zzf:=0
EndIf
ElseIf string(zzp)=string(zzq) Then
zzf:=0
EndIf
EndFor
If zzf=1 Then
If zzn=0 Then
zzr:={zzp}
Else
zzr:=augment(zzr,{zzp})
EndIf
zzn:=zzn+1
EndIf
EndFor
If zzn=0 Then
Return mid({0},1,0)
EndIf
Return zzr
EndFunc
