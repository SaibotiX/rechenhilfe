## name: geradepr
## gruppe: 11
## syntax: geradepr(P,g)
## kurz: Gerade X=P+t·g (2D): k, d, Winkel, Normalvektor, a·x+b·y=c
## param: P | Punkt der Geraden als Liste | {1,2}
## param: g | Richtungsvektor als Liste | {3,4}
## beispiel: geradepr({1,2},{3,4})
## hinweis: Jedes Vielfache der Vektoren und von a, b, c beschreibt dieselbe Gerade
Define LibPub geradepr(zzp,zzg)=Func
©geradepr(P,g): Gerade X=P+t·g in der Ebene: k, d, a·x+b·y=c
Local zzmo,zzdm,zzh,zzi,zzj,zzn,zza,zzb,zzc,zzk,zzd,zzw,zzx0,zzpf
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
If getType(zzg)="NUM" Then
Return "Fehler: g muss ein Vektor sein, z. B. {3,4}"
EndIf
zzdm:=dim(zzg)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: g muss ein Vektor sein, z. B. {3,4}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzg[zzi,zzj]
EndFor
EndFor
zzg:=zzh
EndIf
If dim(zzp)/=2 or dim(zzg)/=2 Then
Return "Fehler: P und g brauchen je 2 Koordinaten (nur Ebene)"
EndIf
If zzg[1]=0 and zzg[2]=0 Then
Return "Fehler: der Richtungsvektor darf nicht der Nullvektor sein"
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
