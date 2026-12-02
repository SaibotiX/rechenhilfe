## name: rzb
## gruppe: 26
## syntax: rzb(r,ω,RZB)
## kurz: Relative Zentrifugalbeschleunigung RZB=ω²·r/g (g=9.81), x=gesucht
## param: r | Radius der Zentrifuge in m | 0.1
## param: ω | Winkelgeschwindigkeit in 1/s (3000 UpM = 100·π) | 100*pi
## param: RZB | relative Zentrifugalbeschleunigung (Vielfaches von g) | x
## beispiel: rzb(0.1,100*pi,x)
## hinweis: r in Metern, ω in 1/s; die Tabelle zeigt zusätzlich die Drehzahl in U/min
Define LibPub rzb(zzr,zzom,zzz)=Func
©rzb(r,ω,RZB): RZB=ω²·r/9.81 – gesuchte Größe als x eingeben
Local zzmo,zzu,zzneg,zza,zzb,zzc
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzr)="x" Then
zzu:=zzu+1
Else
If approx(zzr)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzom)="x" Then
zzu:=zzu+1
Else
If approx(zzom)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzz)="x" Then
zzu:=zzu+1
Else
If approx(zzz)<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zza:=zzr
zzb:=zzom
zzc:=zzz
If string(zzz)="x" Then
zzc:=zzom^2*zzr/9.81
ElseIf string(zzr)="x" Then
zza:=zzz*9.81/zzom^2
Else
zzb:=sqrt(zzz*9.81/zzr)
EndIf
Return ["r (m)",zza;"ω (1/s)",zzb;"Drehzahl (UpM)",zzb*30/pi;"RZB",zzc]
EndFunc
