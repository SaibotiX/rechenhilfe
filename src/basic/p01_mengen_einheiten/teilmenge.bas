## name: teilmenge
## gruppe: 1
## syntax: teilmenge(A,B)
## kurz: Ist A Teilmenge von B? Echte Teilmenge? Sind A und B gleich?
## param: A | Menge als Liste, die Teilmenge sein soll | {2,4}
## param: B | Menge als Liste (Obermenge) | {1,2,3,4,5}
## beispiel: teilmenge({2,4},{1,2,3,4,5})
## hinweis: echte Teilmenge = Teilmenge, aber B enthält mindestens ein Element mehr als A
Define LibPub teilmenge(zza,zzb)=Func
©teilmenge(A,B): Ist A Teilmenge / echte Teilmenge von B? (Listen)
Local zzi,zzj,zzp,zzq,zzpn,zzf,zzs,zzt
zzs:=1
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
If zzf=0 Then
zzs:=0
EndIf
EndFor
zzt:=1
For zzi,1,dim(zzb)
zzp:=zzb[zzi]
zzpn:=0
If getType(zzp)="NUM" Then
zzpn:=1
EndIf
zzf:=0
For zzj,1,dim(zza)
zzq:=zza[zzj]
If zzpn=1 and getType(zzq)="NUM" Then
If zzp=zzq Then
zzf:=1
EndIf
ElseIf string(zzp)=string(zzq) Then
zzf:=1
EndIf
EndFor
If zzf=0 Then
zzt:=0
EndIf
EndFor
Return ["A Teilmenge B",zzs=1;"echte Teilmenge",zzs=1 and zzt=0;"A gleich B",zzs=1 and zzt=1]
EndFunc
