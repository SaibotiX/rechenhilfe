## name: leslie
## gruppe: 28
## syntax: leslie(f,b)
## kurz: Leslie-Matrix aus Fruchtbarkeitsraten f und Übertrittsraten b
## param: f | Fruchtbarkeitsraten f1,…,fn als Liste | {0,2,1.5}
## param: b | Übertrittsraten b1,…,b(n-1) als Liste (0.8 = 80 %) | {0.8,0.3}
## beispiel: leslie({0,2,1.5},{0.8,0.3})
## hinweis: Erste Zeile = f1 … fn, darunter b1 … b(n-1) in der Nebendiagonale, sonst 0. b hat einen Eintrag weniger als f.
Define LibPub leslie(zzf,zzb)=Func
©leslie(f,b): Leslie-Matrix (1. Zeile f, Nebendiagonale b)
Local zzmo,zzd,zzu,zzw,zzi,zzj,zzn,zze,zzq,zzr,zzt
If getType(zzf)="NUM" Then
Return "Fehler: f muss eine Liste sein, z. B. {0,2,1.5}"
EndIf
zzd:=dim(zzf)
If getType(zzd)="NUM" Then
zzu:=zzf
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: f muss eine Liste sein, z. B. {0,2,1.5}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzf[zzi,zzj]
EndFor
EndFor
EndIf
If getType(zzb)="NUM" Then
If dim(zzu)/=2 Then
Return "Fehler: b muss eine Liste sein, z. B. {0.8,0.3}"
EndIf
zzw:={zzb}
Else
zzd:=dim(zzb)
If getType(zzd)="NUM" Then
zzw:=zzb
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: b muss eine Liste sein, z. B. {0.8,0.3}"
EndIf
zzw:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzw[zzi+zzj-1]:=zzb[zzi,zzj]
EndFor
EndFor
EndIf
EndIf
zzn:=dim(zzu)
If zzn<2 Then
Return "Fehler: f braucht mindestens 2 Einträge (2 Altersklassen)"
EndIf
If dim(zzw)/=zzn-1 Then
zzmo:=setMode(5,1)
Return "Fehler: b muss genau einen Eintrag weniger haben als f (f hat "&string(exact(zzn))&", b hat "&string(exact(dim(zzw)))&")"
EndIf
For zzi,1,zzn
zzq:=approx(zzu[zzi])
If getType(zzq)="NUM" Then
If zzq<0 Then
Return "Fehler: die Fruchtbarkeitsraten f dürfen nicht negativ sein"
EndIf
EndIf
EndFor
For zzi,1,zzn-1
zzq:=approx(zzw[zzi])
If getType(zzq)="NUM" Then
If zzq<0 Then
Return "Fehler: die Übertrittsraten b dürfen nicht negativ sein"
EndIf
EndIf
EndFor
zze:=zzu[1]
zzt:=[zze]
For zzj,2,zzn
zze:=zzu[zzj]
zzt:=augment(zzt,[zze])
EndFor
For zzi,2,zzn
If zzi=2 Then
zze:=zzw[1]
zzr:=[zze]
Else
zzr:=[0]
EndIf
For zzj,2,zzn
If zzj=zzi-1 Then
zze:=zzw[zzi-1]
zzr:=augment(zzr,[zze])
Else
zzr:=augment(zzr,[0])
EndIf
EndFor
zzt:=colAugment(zzt,zzr)
EndFor
Return zzt
EndFunc
