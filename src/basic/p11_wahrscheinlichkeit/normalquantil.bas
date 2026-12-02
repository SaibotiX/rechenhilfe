## name: normalquantil
## gruppe: 19
## syntax: normalquantil(μ,σ,p)
## kurz: Normalverteilung umgekehrt: x mit P(X ≤ x) = p (p-Quantil)
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: p | Wahrscheinlichkeit P(X ≤ x), zwischen 0 und 1 | 0.9
## beispiel: normalquantil(100,15,0.9)
## hinweis: Für P(X ≥ x) = p als p den Wert 1−p eingeben. Eingebauter Befehl: invNorm(p,μ,σ)
Define LibPub normalquantil(zzmu,zzsig,zzp)=Func
©normalquantil(μ,σ,p): x mit P(X ≤ x) = p
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzp<=0 or zzp>=1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"
EndIf
Return invNorm(zzp,zzmu,zzsig)
EndFunc
