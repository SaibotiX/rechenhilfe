## name: loga
## gruppe: 4
## syntax: loga(a,b)
## kurz: Logarithmus von b zur Basis a (löst a^x = b)
## param: a | Basis (positiv, nicht 1) | 2
## param: b | Zahl, deren Logarithmus gesucht ist (positiv) | 8
## beispiel: loga(2,8)
## hinweis: Reihenfolge: zuerst die Basis a, dann b. Das Ergebnis x erfüllt a^x = b.
Define LibPub loga(zza,zzb)=Func
©loga(a,b): Logarithmus von b zur Basis a (a>0, a≠1, b>0)
Local zzt,zzu
zzt:=approx(zza)
zzu:=approx(zzb)
If getType(zzt)="NUM" Then
If zzt<=0 or zzt=1 Then
Return "Fehler: die Basis a muss positiv und ungleich 1 sein"
EndIf
EndIf
If getType(zzu)="NUM" Then
If zzu<=0 Then
Return "Fehler: b muss positiv sein (Logarithmus nicht definiert)"
EndIf
EndIf
Return log(zzb,zza)
EndFunc
