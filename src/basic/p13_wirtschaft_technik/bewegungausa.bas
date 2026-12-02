## name: bewegungausa
## gruppe: 24
## syntax: bewegungausa(a,t,v0,s0)
## kurz: Aus a(t): v(t) mit v(0)=v0 und s(t) mit s(0)=s0
## param: a | Beschleunigung a(t) oder Zahl, z. B. 2.5 | 2.5
## param: t | Zeitvariable | t
## param: v0 | Anfangsgeschwindigkeit v(0) | 5
## param: s0 | Weg zur Zeit t = 0 (Startwert s(0)) | 0
## beispiel: bewegungausa(2.5,t,5,0)
## hinweis: Konstantes a ergibt v = a·t+v0 und s = a/2·t²+v0·t+s0. Winkelfunktionen im Bogenmaß.
Define LibPub bewegungausa(zza,zzt,zzv0,zzs0)=Func
©bewegungausa(a,t,v0,s0): v(t) mit v(0)=v0, s(t) mit s(0)=s0 aus a(t)
Local zzmo,zzq,zzf,zzf0,zzs,zzvt,zzg,zzg0
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
Return "Fehler: als Zeitvariable z. B. t angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf:=integral(zza,zzt)
zzf0:=limit(zzf,zzt,0)
zzs:=string(zzf0)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: die Stammfunktion von a ist bei t = 0 nicht definiert – v(0) = v0 ist nicht verwendbar"
EndIf
zzvt:=zzf-zzf0+zzv0
zzg:=integral(zzvt,zzt)
zzg0:=limit(zzg,zzt,0)
zzs:=string(zzg0)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: die Stammfunktion von v ist bei t = 0 nicht definiert – s(0) = s0 ist nicht verwendbar"
EndIf
Return ["s(t)",zzg-zzg0+zzs0;"v(t)",zzvt;"a(t)",zza]
EndFunc
