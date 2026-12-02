## name: nachfrage
## gruppe: 12
## syntax: nachfrage(A,x)
## kurz: Nachfragevektor n = (E-A)·x aus Produktion x (Leontief)
## param: A | Verflechtungsmatrix (quadratisch), z. B. [0.2,0.3;0.4,0.1] | [0.2,0.3;0.4,0.1]
## param: x | Produktionsvektor als Liste, z. B. {150,200} | {150,200}
## beispiel: nachfrage([0.2,0.3;0.4,0.1],{150,200})
## hinweis: n = x - A·x: was nach dem Eigenverbrauch A·x für den Markt übrig bleibt.
Define LibPub nachfrage(zza,zzx)=Func
©nachfrage(A,x): Nachfragevektor n = (E-A)·x = x - A·x (Liste)
Local zzmo,zzd,zzm,zzu,zzi,zzj,zzs,zzr
If getType(zza)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix sein, z. B. [0.2,0.3;0.4,0.1]"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
Return "Fehler: A muss eine quadratische Matrix in eckigen Klammern sein, z. B. [0.2,0.3;0.4,0.1]"
EndIf
If zzd[1]/=zzd[2] Then
zzmo:=setMode(5,1)
Return "Fehler: die Verflechtungsmatrix A muss quadratisch sein (A ist "&string(exact(zzd[1]))&" × "&string(exact(zzd[2]))&")"
EndIf
zzm:=zzd[1]
If getType(zzx)="NUM" Then
Return "Fehler: x muss ein Vektor sein, z. B. {150,200}"
EndIf
zzd:=dim(zzx)
If getType(zzd)="NUM" Then
zzu:=zzx
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: x muss ein Vektor sein, z. B. {150,200}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzx[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzm Then
zzmo:=setMode(5,1)
Return "Fehler: x muss so viele Einträge haben wie A Zeilen hat ("&string(exact(zzm))&")"
EndIf
zzr:=newList(zzm)
For zzi,1,zzm
zzs:=zzu[zzi]
For zzj,1,zzm
zzs:=zzs-zza[zzi,zzj]*zzu[zzj]
EndFor
zzr[zzi]:=zzs
EndFor
Return zzr
EndFunc
