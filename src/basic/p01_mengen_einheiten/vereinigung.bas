## name: vereinigung
## gruppe: 1
## syntax: vereinigung(A,B)
## kurz: Vereinigung von A und B: Elemente, die in A oder in B liegen
## param: A | erste Menge als Liste | {1,2,3,4,5}
## param: B | zweite Menge als Liste | {4,5,6,7}
## beispiel: vereinigung({1,2,3,4,5},{4,5,6,7})
## hinweis: Reihenfolge: zuerst die Elemente von A, dann die neuen aus B (jedes nur einmal)
Define LibPub vereinigung(zza,zzb)=Func
©vereinigung(A,B): Vereinigung (alle Elemente) von A und B
Local zzk,zzl,zzi,zzj,zzn,zzp,zzq,zzpn,zzf,zzr
zzn:=0
zzr:={0}
For zzk,1,2
If zzk=1 Then
zzl:=zza
Else
zzl:=zzb
EndIf
For zzi,1,dim(zzl)
zzp:=zzl[zzi]
zzpn:=0
If getType(zzp)="NUM" Then
zzpn:=1
EndIf
zzf:=1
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
EndFor
If zzn=0 Then
Return mid({0},1,0)
EndIf
Return zzr
EndFunc
