## name: quadgl
## gruppe: 5
## syntax: quadgl(a,b,c)
## kurz: Löst a·x²+b·x+c=0 (große Lösungsformel), dazu Scheitelpunkt
## param: a | Koeffizient von x² (nicht 0) | 1
## param: b | Koeffizient von x | -1
## param: c | Konstante | -1
## beispiel: quadgl(1,-1,-1)
## hinweis: Bei negativer Diskriminante gibt es keine reelle Lösung; x1 und x2 sind dann komplexe Zahlen.
Define LibPub quadgl(zza,zzb,zzc)=Func
©quadgl(a,b,c): löst a·x²+b·x+c=0 (auch komplex), Scheitelpunkt
Local zzmo,zzta,zztb,zztc,zzd,zzw,zzx1,zzx2,zzn
zzta:=approx(zza)
zztb:=approx(zzb)
zztc:=approx(zzc)
If getType(zzta)/="NUM" or getType(zztb)/="NUM" or getType(zztc)/="NUM" Then
Return "Fehler: a, b und c müssen reelle Zahlen sein"
EndIf
If zzta=0 Then
If zztb=0 Then
Return "Fehler: a darf nicht 0 sein (keine quadratische Gleichung)"
EndIf
Return "Fehler: a darf nicht 0 sein (lineare Gleichung mit x = "&string(0-zzc/zzb)&")"
EndIf
zzmo:=setMode(4,2)
zzd:=zzb^2-4*zza*zzc
zzw:=sqrt(zzd)
If zzta>0 Then
zzx1:=(0-zzb-zzw)/(2*zza)
zzx2:=(0-zzb+zzw)/(2*zza)
Else
zzx1:=(0-zzb+zzw)/(2*zza)
zzx2:=(0-zzb-zzw)/(2*zza)
EndIf
If zzd>0 Then
zzn:=2
ElseIf zzd=0 Then
zzn:=1
Else
zzn:=0
EndIf
Return ["Diskriminante",zzd;"Reelle Lösungen",zzn;"x1",zzx1;"x2",zzx2;"Scheitel xs",(0-zzb)/(2*zza);"Scheitel ys",zzc-zzb^2/(4*zza)]
EndFunc
