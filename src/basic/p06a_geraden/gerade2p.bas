## name: gerade2p
## gruppe: 11
## syntax: gerade2p(P,Q)
## kurz: Gerade durch 2 Punkte: k, d, Winkel, Vektoren, a·x+b·y=c
## param: P | 1. Punkt als Liste, z. B. {1,2} (im Raum {1,1,0}) | {1,2}
## param: Q | 2. Punkt als Liste, z. B. {4,8} | {4,8}
## beispiel: gerade2p({1,2},{4,8})
## hinweis: Jedes Vielfache der Vektoren und von a, b, c beschreibt dieselbe Gerade
Define LibPub gerade2p(zzp,zzq)=Func
©gerade2p(P,Q): Gerade durch P und Q, z. B. gerade2p({1,2},{4,8})
Local zzmo,zzdm,zzh,zzi,zzj,zzg,zzn,zza,zzb,zzc,zzk,zzd,zzw,zzx0,zzpf
zzmo:=setMode(2,2)
If getType(zzp)="NUM" Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzp[zzi,zzj]
EndFor
EndFor
zzp:=zzh
EndIf
If getType(zzq)="NUM" Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzq)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzq[zzi,zzj]
EndFor
EndFor
zzq:=zzh
EndIf
If dim(zzp)/=dim(zzq) Then
Return "Fehler: P und Q brauchen gleich viele Koordinaten (2 oder 3)"
EndIf
If dim(zzp)/=2 and dim(zzp)/=3 Then
Return "Fehler: P und Q brauchen je 2 oder 3 Koordinaten"
EndIf
zzg:=zzq-zzp
If dim(zzp)=3 Then
If zzg[1]=0 and zzg[2]=0 and zzg[3]=0 Then
Return "Fehler: P und Q sind gleich (keine eindeutige Gerade)"
EndIf
Return ["Richtungsvektor",string(zzg);"Parameterform","X = "&string(zzp)&" + t·"&string(zzg)]
EndIf
If zzg[1]=0 and zzg[2]=0 Then
Return "Fehler: P und Q sind gleich (keine eindeutige Gerade)"
EndIf
zzn:={0-zzg[2],zzg[1]}
zza:=zzn[1]
zzb:=zzn[2]
zzc:=zza*zzp[1]+zzb*zzp[2]
If zzb=0 Then
zzk:="senkrecht: kein k"
zzd:="senkrecht: kein d"
zzw:=90
zzx0:=zzc/zza
Else
zzk:=(0-zza)/zzb
zzd:=zzc/zzb
zzw:=approx(arctan(zzk))
If zza=0 Then
If zzc=0 Then
zzx0:="alle x (y=0)"
Else
zzx0:="keine (waagrecht)"
EndIf
Else
zzx0:=zzc/zza
EndIf
EndIf
zzpf:="X = "&string(zzp)&" + t·"&string(zzg)
Return ["Steigung k",zzk;"Abschnitt d",zzd;"Winkel α (°)",zzw;"Richtungsvektor",string(zzg);"Normalvektor",string(zzn);"a (a·x+b·y=c)",zza;"b (a·x+b·y=c)",zzb;"c (a·x+b·y=c)",zzc;"Nullstelle",zzx0;"Parameterform",zzpf]
EndFunc
