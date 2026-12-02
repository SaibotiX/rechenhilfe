## name: bewegungausv
## gruppe: 24
## syntax: bewegungausv(v,t,s0)
## kurz: Aus v(t): Weg s(t) mit s(0)=s0 und Beschleunigung a(t)=v'(t)
## param: v | Geschwindigkeit v(t), z. B. 2.5*t+5 | 2.5*t+5
## param: t | Zeitvariable | t
## param: s0 | Weg zur Zeit t = 0 (Startwert s(0)) | 0
## beispiel: bewegungausv(2.5*t+5,t,0)
## hinweis: s(t) = s0 + Integral von 0 bis t über v. Winkelfunktionen im Bogenmaß.
Define LibPub bewegungausv(zzv,zzt,zzs0)=Func
©bewegungausv(v,t,s0): s(t) mit s(0)=s0 und a(t)=v'(t) aus v(t)
Local zzmo,zzq,zzf,zzf0,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
Return "Fehler: als Zeitvariable z. B. t angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf:=integral(zzv,zzt)
zzf0:=limit(zzf,zzt,0)
zzs:=string(zzf0)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: die Stammfunktion von v ist bei t = 0 nicht definiert – s(0) = s0 ist nicht verwendbar"
EndIf
Return ["s(t)",zzf-zzf0+zzs0;"v(t)",zzv;"a(t) = v'(t)",derivative(zzv,zzt)]
EndFunc
