## name: geradepn
## gruppe: 11
## syntax: geradepn(P,n)
## kurz: Gerade n·X=n·P (2D): k, d, Winkel, Richtungsvektor, a·x+b·y=c
## param: P | Punkt der Geraden als Liste | {3,1}
## param: n | Normalvektor als Liste | {2,-1}
## beispiel: geradepn({3,1},{2,-1})
## hinweis: Jedes Vielfache der Vektoren und von a, b, c beschreibt dieselbe Gerade
Define LibPub geradepn(zzp,zzn)=Func
©geradepn(P,n): Gerade n·X=n·P in der Ebene: k, d, a·x+b·y=c
Local zzmo,zzdm,zzh,zzi,zzj,zzg,zza,zzb,zzc,zzk,zzd,zzw,zzx0,zzpf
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
If getType(zzn)="NUM" Then
Return "Fehler: n muss ein Vektor sein, z. B. {3,4}"
EndIf
zzdm:=dim(zzn)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: n muss ein Vektor sein, z. B. {3,4}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzn[zzi,zzj]
EndFor
EndFor
zzn:=zzh
EndIf
If dim(zzp)/=2 or dim(zzn)/=2 Then
Return "Fehler: P und n brauchen je 2 Koordinaten (nur Ebene)"
EndIf
If zzn[1]=0 and zzn[2]=0 Then
Return "Fehler: der Normalvektor darf nicht der Nullvektor sein"
EndIf
zzg:={0-zzn[2],zzn[1]}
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
