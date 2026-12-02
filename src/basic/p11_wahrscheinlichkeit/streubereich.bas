## name: streubereich
## gruppe: 19
## syntax: streubereich(μ,σ,γ)
## kurz: (1−α)-Zufallsstreubereich für einen Einzelwert: μ ± z·σ
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0) | 15
## param: γ | Wahrscheinlichkeit γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: streubereich(100,15,0.95)
## hinweis: z = z(1−α/2) exakt gerechnet; mit dem gerundeten Tabellenwert (1.645, 1.960, 2.576) weichen die Grenzen leicht ab. 0.95 und 0.05 ergeben dasselbe
Define LibPub streubereich(zzmu,zzsig,zzga)=Func
©streubereich(μ,σ,γ): Zufallsstreubereich μ ± z·σ für einen Einzelwert
Local zzmo,zzal,zzz,zzh
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzga<=0 or zzga>=1 Then
Return "Fehler: γ muss zwischen 0 und 1 liegen (z. B. 0.95 oder 95%)"
EndIf
If zzga<0.5 Then
zzal:=zzga
Else
zzal:=1-zzga
EndIf
zzz:=invNorm(1-zzal/2)
zzh:=zzz*zzsig
Return ["γ = 1-α",1-zzal;"α",zzal;"z(1-α/2)",zzz;"untere Grenze",zzmu-zzh;"obere Grenze",zzmu+zzh;"halbe Breite",zzh]
EndFunc
