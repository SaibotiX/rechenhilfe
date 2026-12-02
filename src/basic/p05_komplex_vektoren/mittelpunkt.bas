## name: mittelpunkt
## gruppe: 10
## syntax: mittelpunkt(P,Q)
## kurz: Mittelpunkt (Halbierungspunkt) der Strecke PQ
## param: P | Punkt als Liste, z. B. {1,2} | {1,2}
## param: Q | Punkt als Liste, z. B. {4,6} | {4,6}
## beispiel: mittelpunkt({1,2},{4,6})
Define LibPub mittelpunkt(zzp,zzq)=Func
©mittelpunkt(P,Q): Mittelpunkt der Strecke PQ = (P + Q)/2
Local zzd,zzi,zzj,zzu,zzv
If getType(zzp)="NUM" Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzd:=dim(zzp)
If getType(zzd)="NUM" Then
zzu:=zzp
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzp[zzi,zzj]
EndFor
EndFor
EndIf
If getType(zzq)="NUM" Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzd:=dim(zzq)
If getType(zzd)="NUM" Then
zzv:=zzq
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzv:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzv[zzi+zzj-1]:=zzq[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=dim(zzv) Then
Return "Fehler: P und Q müssen gleich viele Koordinaten haben"
EndIf
Return (zzu+zzv)/2
EndFunc
