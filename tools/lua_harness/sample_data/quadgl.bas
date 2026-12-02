## name: quadgl
## gruppe: 5
## syntax: quadgl(a,b,c)
## kurz: Löst a·x²+b·x+c=0 (auch komplexe Lösungen), Scheitelpunkt
## param: a | Koeffizient von x² (nicht 0) | 1
## param: b | Koeffizient von x | -1
## param: c | Konstante | -1
## beispiel: quadgl(1,-1,-1)
Define LibPub quadgl(zza,zzb,zzc)=Func
©quadgl(a,b,c): Löst a·x²+b·x+c=0 (auch komplex), Scheitel
Local zzmo,zzd
If zza=0 Then
Return "Fehler: a darf nicht 0 sein (keine quadratische Gleichung)"
EndIf
zzmo:=setMode(4,2)
zzd:=zzb^2-4*zza*zzc
Return ["Diskriminante",zzd;"x1",(0-zzb-sqrt(zzd))/(2*zza);"x2",(0-zzb+sqrt(zzd))/(2*zza);"Scheitel xs",(0-zzb)/(2*zza);"Scheitel ys",zzc-zzb^2/(4*zza)]
EndFunc
