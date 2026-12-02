## name: rotvolumenx
## gruppe: 16
## syntax: rotvolumenx(f,x,a,b)
## kurz: Rotation von y = f(x) um die x-Achse: Vx = π·Integral von y² dx
## param: f | Funktionsterm y = f(x), z. B. sqrt(x) | sqrt(x)
## param: x | Variable | x
## param: a | linke Grenze (x-Wert) | 0
## param: b | rechte Grenze (x-Wert) | 4
## beispiel: rotvolumenx(sqrt(x),x,0,4)
Define LibPub rotvolumenx(zzf,zzv,zza,zzb)=Func
©rotvolumenx(f,x,a,b): Rotation um die x-Achse, Vx = π·∫f² von a bis b
Local zzmo,zzq,zzp,zzlo,zzhi,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzlo:=zza
zzhi:=zzb
zzq:=approx(zza)
zzp:=approx(zzb)
If getType(zzq)="NUM" Then
If getType(zzp)="NUM" Then
If zzq>zzp Then
zzlo:=zzb
zzhi:=zza
EndIf
EndIf
EndIf
zzr:=pi*integral(zzf^2,zzv,zzlo,zzhi)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: das Volumen existiert nicht (Polstelle oder Lücke zwischen a und b?)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: das Volumen ist unendlich groß"
EndIf
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
