## name: streubereichmw
## gruppe: 19
## syntax: streubereichmw(μ,σ,n,γ)
## kurz: (1−α)-Zufallsstreubereich für den Stichprobenmittelwert: μ ± z·σ/√n
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ der Einzelwerte (größer als 0) | 15
## param: n | Stichprobenumfang (natürliche Zahl ≥ 1) | 25
## param: γ | Wahrscheinlichkeit γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: streubereichmw(100,15,25,0.95)
## hinweis: z = z(1−α/2) exakt gerechnet; mit dem gerundeten Tabellenwert (1.645, 1.960, 2.576) weichen die Grenzen leicht ab
Define LibPub streubereichmw(zzmu,zzsig,zzn,zzga)=Func
©streubereichmw(μ,σ,n,γ): Zufallsstreubereich μ ± z·σ/√n für den Mittelwert
Local zzmo,zzal,zzz,zzh
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzn<1 or fPart(zzn)/=0 Then
Return "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 1 sein"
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
zzh:=zzz*zzsig/sqrt(zzn)
Return ["γ = 1-α",1-zzal;"α",zzal;"z(1-α/2)",zzz;"untere Grenze",zzmu-zzh;"obere Grenze",zzmu+zzh;"halbe Breite",zzh]
EndFunc
