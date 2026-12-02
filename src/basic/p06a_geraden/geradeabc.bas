## name: geradeabc
## gruppe: 11
## syntax: geradeabc(a,b,c)
## kurz: Gerade a·x+b·y=c: k, d, Winkel, Vektoren, Nullstelle
## param: a | Koeffizient von x | 2
## param: b | Koeffizient von y (0 = senkrechte Gerade) | 3
## param: c | rechte Seite | 12
## beispiel: geradeabc(2,3,12)
## hinweis: Jedes Vielfache der Vektoren und von a, b, c beschreibt dieselbe Gerade
Define LibPub geradeabc(zza,zzb,zzc)=Func
©geradeabc(a,b,c): Gerade a·x+b·y=c: k, d, Winkel, Vektoren
Local zzmo,zzg,zzn,zzk,zzd,zzw,zzx0,zzpp,zzpf
zzmo:=setMode(2,2)
If zza=0 and zzb=0 Then
Return "Fehler: a und b dürfen nicht beide 0 sein"
EndIf
zzn:={zza,zzb}
zzg:={0-zzb,zza}
If zzb=0 Then
zzpp:={zzc/zza,0}
zzk:="senkrecht: kein k"
zzd:="senkrecht: kein d"
zzw:=90
zzx0:=zzc/zza
Else
zzpp:={0,zzc/zzb}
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
zzpf:="X = "&string(zzpp)&" + t·"&string(zzg)
Return ["Steigung k",zzk;"Abschnitt d",zzd;"Winkel α (°)",zzw;"Richtungsvektor",string(zzg);"Normalvektor",string(zzn);"a (a·x+b·y=c)",zza;"b (a·x+b·y=c)",zzb;"c (a·x+b·y=c)",zzc;"Nullstelle",zzx0;"Parameterform",zzpf]
EndFunc
