## name: kreuzprodukt
## gruppe: 10
## syntax: kreuzprodukt(a,b)
## kurz: Vektorprodukt (Kreuzprodukt) im Raum, steht normal auf a und b
## param: a | Vektor mit 3 Komponenten, z. B. {1,2,3} | {1,2,3}
## param: b | Vektor mit 3 Komponenten, z. B. {4,5,6} | {4,5,6}
## beispiel: kreuzprodukt({1,2,3},{4,5,6})
## hinweis: Reihenfolge beachten: kreuzprodukt(b,a) ergibt den Gegenvektor
Define LibPub kreuzprodukt(zza,zzb)=Func
©kreuzprodukt(a,b): Vektorprodukt (Kreuzprodukt), 3 Komponenten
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
If dim(zzu)/=3 or dim(zzv)/=3 Then
Return "Fehler: a und b müssen je 3 Komponenten haben"
EndIf
Return {zzu[2]*zzv[3]-zzu[3]*zzv[2],zzu[3]*zzv[1]-zzu[1]*zzv[3],zzu[1]*zzv[2]-zzu[2]*zzv[1]}
EndFunc
