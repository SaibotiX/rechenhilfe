## name: hoechstpreis
## gruppe: 23
## syntax: hoechstpreis(pN,x)
## kurz: Höchstpreis pN(0) der Preisfunktion der Nachfrage
## param: pN | Preisfunktion der Nachfrage pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: hoechstpreis(120-6*x,x)
Define LibPub hoechstpreis(zzpn,zzv)=Func
©hoechstpreis(pN,x): Höchstpreis pN(0)
Local zzmo,zzq,zzh,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzh:=limit(zzpn,zzv,0)
zzs:=string(zzh)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: pN(0) ist nicht definiert – kein Höchstpreis"
EndIf
zzq:=approx(zzh)
If getType(zzq)/="NUM" Then
Return "Fehler: pN(0) ist keine Zahl – pN darf nur die Mengenvariable enthalten"
EndIf
Return zzh
EndFunc
