## name: population
## gruppe: 28
## syntax: population(L,p0,k)
## kurz: Populationsvektor p_k = L^k·p0 nach k Perioden
## param: L | Leslie- oder Übergangsmatrix (quadratisch) | [6,0.025;4,0]
## param: p0 | Anfangspopulation als Liste | {1,0}
## param: k | Anzahl der Perioden (ganze Zahl ab 0) | 3
## beispiel: population([6,0.025;4,0],{1,0},3)
## hinweis: Alle Zwischenschritte p0 … pk mit Summen zeigt populationen(L,p0,k).
Define LibPub population(zzl,zzp0,zzk)=Func
©population(L,p0,k): Populationsvektor p_k = L^k·p0 (Liste)
Local zzmo,zzd,zzn,zzu,zzi,zzj,zzt,zzs,zzw
If getType(zzl)="NUM" Then
Return "Fehler: L muss eine quadratische Matrix sein, z. B. [6,0.025;4,0]"
EndIf
zzd:=dim(zzl)
If getType(zzd)="NUM" Then
Return "Fehler: L muss eine quadratische Matrix in eckigen Klammern sein, z. B. [6,0.025;4,0]"
EndIf
If zzd[1]/=zzd[2] Then
zzmo:=setMode(5,1)
Return "Fehler: L muss quadratisch sein (L ist "&string(exact(zzd[1]))&" × "&string(exact(zzd[2]))&")"
EndIf
zzn:=zzd[1]
If getType(zzp0)="NUM" Then
Return "Fehler: p0 muss ein Vektor sein, z. B. {1,0}"
EndIf
zzd:=dim(zzp0)
If getType(zzd)="NUM" Then
zzu:=zzp0
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: p0 muss ein Vektor sein, z. B. {1,0}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzp0[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzn Then
zzmo:=setMode(5,1)
Return "Fehler: p0 braucht so viele Einträge, wie L Zeilen hat ("&string(exact(zzn))&")"
EndIf
If getType(zzk)/="NUM" Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 3"
EndIf
If zzk<0 Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 3"
EndIf
If fPart(zzk)/=0 Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 3"
EndIf
For zzt,1,zzk
zzw:=newList(zzn)
For zzi,1,zzn
zzs:=0
For zzj,1,zzn
zzs:=zzs+zzl[zzi,zzj]*zzu[zzj]
EndFor
zzw[zzi]:=zzs
EndFor
zzu:=zzw
EndFor
Return zzu
EndFunc
