## name: schnittmenge
## gruppe: 1
## syntax: schnittmenge(A,B)
## kurz: Durchschnitt von A und B: Elemente, die in A und in B liegen
## param: A | erste Menge als Liste | {1,2,3,4,5}
## param: B | zweite Menge als Liste | {4,5,6,7}
## beispiel: schnittmenge({1,2,3,4,5},{4,5,6,7})
## hinweis: Ergebnis {} bedeutet leere Menge (A und B haben kein gemeinsames Element)
Define LibPub schnittmenge(zza,zzb)=Func
©schnittmenge(A,B): Durchschnitt (gemeinsame Elemente) von A und B
Local zzi,zzj,zzn,zzp,zzq,zzpn,zzf,zzr
zzn:=0
zzr:={0}
For zzi,1,dim(zza)
zzp:=zza[zzi]
zzpn:=0
If getType(zzp)="NUM" Then
zzpn:=1
EndIf
zzf:=0
For zzj,1,dim(zzb)
zzq:=zzb[zzj]
If zzpn=1 and getType(zzq)="NUM" Then
If zzp=zzq Then
zzf:=1
EndIf
ElseIf string(zzp)=string(zzq) Then
zzf:=1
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
