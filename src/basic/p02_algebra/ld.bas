## name: ld
## gruppe: 4
## syntax: ld(b)
## kurz: Logarithmus zur Basis 2 (Logarithmus dualis)
## param: b | Zahl, deren Logarithmus gesucht ist (positiv) | 8
## beispiel: ld(8)
Define LibPub ld(zzb)=Func
©ld(b): Logarithmus zur Basis 2 von b, b>0
Local zzu
zzu:=approx(zzb)
If getType(zzu)="NUM" Then
If zzu<=0 Then
Return "Fehler: b muss positiv sein (Logarithmus nicht definiert)"
EndIf
EndIf
Return log(zzb,2)
EndFunc
