## name: produktion
## gruppe: 12
## syntax: produktion(A,n)
## kurz: Produktionsvektor x = (E-A)^-1·n aus Nachfrage n (Leontief)
## param: A | Verflechtungsmatrix (quadratisch), z. B. [0.2,0.3;0.4,0.1] | [0.2,0.3;0.4,0.1]
## param: n | Nachfragevektor als Liste, z. B. {60,120} | {60,120}
## beispiel: produktion([0.2,0.3;0.4,0.1],{60,120})
## hinweis: Es gilt x = A·x + n. Probe mit nachfrage(A,x). Wirtschaftlich sinnvoll nur, wenn alle Werte von x positiv sind.
Define LibPub produktion(zza,zzn)=Func
©produktion(A,n): Produktionsvektor x = (E-A)^-1·n (Liste)
Local zzmo,zzd,zzm,zzu,zzi,zzj,zze,zzt,zzc,zzs,zzx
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
If getType(zzn)="NUM" Then
Return "Fehler: n muss ein Vektor sein, z. B. {60,120}"
EndIf
zzd:=dim(zzn)
If getType(zzd)="NUM" Then
zzu:=zzn
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: n muss ein Vektor sein, z. B. {60,120}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzn[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzm Then
zzmo:=setMode(5,1)
Return "Fehler: n muss so viele Einträge haben wie A Zeilen hat ("&string(exact(zzm))&")"
EndIf
zze:=identity(exact(zzm))-zza
zzt:=det(zze)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: det(E-A) = 0, E-A ist nicht invertierbar - keine eindeutige Lösung"
EndIf
EndIf
zzc:=zze^(0-1)
zzx:=newList(zzm)
For zzi,1,zzm
zzs:=0
For zzj,1,zzm
zzs:=zzs+zzc[zzi,zzj]*zzu[zzj]
EndFor
zzx[zzi]:=zzs
EndFor
Return zzx
EndFunc
