## name: geradekd
## gruppe: 11
## syntax: geradekd(k,d)
## kurz: Gerade y=k·x+d: Winkel, Vektoren, a·x+b·y=c, Nullstelle
## param: k | Steigung | 2
## param: d | Abschnitt auf der y-Achse | -3
## beispiel: geradekd(2,-3)
## hinweis: Jedes Vielfache der Vektoren und von a, b, c beschreibt dieselbe Gerade
Define LibPub geradekd(zzk,zzd)=Func
©geradekd(k,d): Gerade y=k·x+d: Winkel, Vektoren, a·x+b·y=c
Local zzmo,zzg,zzn,zzw,zzx0,zzpf
zzmo:=setMode(2,2)
zzg:={1,zzk}
zzn:={0-zzk,1}
zzw:=approx(arctan(zzk))
If zzk=0 Then
If zzd=0 Then
zzx0:="alle x (y=0)"
Else
zzx0:="keine (waagrecht)"
EndIf
Else
zzx0:=(0-zzd)/zzk
EndIf
zzpf:="X = "&string({0,zzd})&" + t·"&string(zzg)
Return ["Steigung k",zzk;"Abschnitt d",zzd;"Winkel α (°)",zzw;"Richtungsvektor",string(zzg);"Normalvektor",string(zzn);"a (a·x+b·y=c)",0-zzk;"b (a·x+b·y=c)",1;"c (a·x+b·y=c)",zzd;"Nullstelle",zzx0;"Parameterform",zzpf]
EndFunc
