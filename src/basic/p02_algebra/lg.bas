## name: lg
## gruppe: 4
## syntax: lg(b)
## kurz: Dekadischer Logarithmus lg(b) = Logarithmus zur Basis 10
## param: b | Zahl, deren Logarithmus gesucht ist (positiv) | 1000
## beispiel: lg(1000)
Define LibPub lg(zzb)=Func
©lg(b): dekadischer Logarithmus (Basis 10) von b, b>0
Local zzu
zzu:=approx(zzb)
If getType(zzu)="NUM" Then
If zzu<=0 Then
Return "Fehler: b muss positiv sein (Logarithmus nicht definiert)"
EndIf
EndIf
Return log(zzb,10)
EndFunc
