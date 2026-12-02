## name: normalsymm
## gruppe: 19
## syntax: normalsymm(μ,σ,P)
## kurz: Um μ symmetrischer Bereich [μ−z·σ; μ+z·σ] mit Wahrscheinlichkeit P
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: P | Wahrscheinlichkeit des Bereichs, z. B. 0.95 | 0.95
## beispiel: normalsymm(100,15,0.95)
## hinweis: z erfüllt 2·phi(z) − 1 = P. Tabellenwerte: P = 90 % → z ≈ 1.645, 95 % → 1.960, 99 % → 2.576
Define LibPub normalsymm(zzmu,zzsig,zzp)=Func
©normalsymm(μ,σ,P): symmetrischer Bereich μ ± z·σ mit Wahrscheinlichkeit P
Local zzmo,zzz
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzp<=0 or zzp>=1 Then
Return "Fehler: P muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"
EndIf
zzz:=invNorm((1+zzp)/2)
Return ["z",zzz;"untere Grenze",zzmu-zzz*zzsig;"obere Grenze",zzmu+zzz*zzsig]
EndFunc
