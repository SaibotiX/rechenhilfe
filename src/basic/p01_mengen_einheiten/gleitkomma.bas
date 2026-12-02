## name: gleitkomma
## gruppe: 25
## syntax: gleitkomma(z)
## kurz: Normierte Gleitkommadarstellung z = m·10^p (m von 1 bis unter 10)
## param: z | Zahl, z. B. 0.00032 oder 123456 | 0.00032
## beispiel: gleitkomma(0.00032)
## hinweis: Ergebnis lesen als z = m·10^p; für z = 0 werden m = 0 und p = 0 ausgegeben
Define LibPub gleitkomma(zzz)=Func
©gleitkomma(z): z = m·10^p mit Mantisse m (1 bis unter 10) und Exponent p
Local zzw,zzim,zzm,zzp,zzmo
zzmo:=setMode(5,1)
zzw:=approx(zzz)
If getType(zzw)/="NUM" Then
Return "Fehler: z muss eine reelle Zahl sein"
EndIf
zzim:=imag(zzw)
If zzim/=0 Then
Return "Fehler: z muss eine reelle Zahl sein"
EndIf
If zzz=0 Then
Return ["Mantisse m",0;"Exponent p",0]
EndIf
zzm:=zzz
zzp:=0
While abs(zzm)>=10
zzm:=zzm/10
zzp:=zzp+1
EndWhile
While abs(zzm)<1
zzm:=zzm*10
zzp:=zzp-1
EndWhile
Return ["Mantisse m",approx(zzm);"Exponent p",zzp]
EndFunc
