## name: bogenlaenge
## gruppe: 16
## syntax: bogenlaenge(f,x,a,b)
## kurz: Bogenlänge s = Integral von sqrt(1+f'(x)²) von a bis b (Dezimalzahl)
## param: f | Funktionsterm, z. B. x^(3/2) | x^(3/2)
## param: x | Variable | x
## param: a | linke Grenze | 0
## param: b | rechte Grenze | 4
## beispiel: bogenlaenge(x^(3/2),x,0,4)
## hinweis: Ergebnis als Dezimalzahl (numerische Integration). Winkel im Bogenmaß.
Define LibPub bogenlaenge(zzf,zzv,zza,zzb)=Func
©bogenlaenge(f,x,a,b): Bogenlänge ∫√(1+f'²) von a bis b (Dezimalzahl)
Local zzmo,zzq,zzp,zzlo,zzhi,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzmo:=setMode(5,2)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zza)
zzp:=approx(zzb)
If getType(zzq)/="NUM" or getType(zzp)/="NUM" Then
Return "Fehler: die Grenzen a und b müssen Zahlen sein"
EndIf
zzlo:=zza
zzhi:=zzb
If zzq>zzp Then
zzlo:=zzb
zzhi:=zza
EndIf
zzr:=arcLen(zzf,zzv,zzlo,zzhi)
zzs:=string(zzr)
If zzs="undef" or inString(zzs,"∞")>0 Then
Return "Fehler: die Bogenlänge existiert nicht (f ist zwischen a und b nicht überall differenzierbar)"
EndIf
Return zzr
EndFunc
