## name: sinwinkel
## gruppe: 8
## syntax: sinwinkel(s)
## kurz: Beide Winkel zwischen 0° und 180° mit dem Sinuswert s
## param: s | Sinuswert (0 bis 1) | 1/2
## beispiel: sinwinkel(1/2)
## hinweis: Ergebnis: Liste mit α und 180°-α in Grad; im Dreieck prüfen, ob beide Winkel möglich sind (Winkelsumme 180°)
Define LibPub sinwinkel(zzs)=Func
©sinwinkel(s): beide Winkel in [0°,180°] mit sin(α)=s
Local zzmo,zzw,zzsa
zzmo:=setMode(2,2)
zzsa:=approx(zzs)
If zzsa<0 or zzsa>1 Then
Return "Fehler: s muss zwischen 0 und 1 liegen (Winkel von 0° bis 180°)"
EndIf
zzw:=arcsin(zzs)
If getType(zzw)/="NUM" Then
zzw:=approx(zzw)
EndIf
If zzsa>=1 Then
Return {zzw}
EndIf
Return {zzw,180-zzw}
EndFunc
