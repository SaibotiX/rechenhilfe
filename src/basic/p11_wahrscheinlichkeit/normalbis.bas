## name: normalbis
## gruppe: 19
## syntax: normalbis(μ,σ,b)
## kurz: Normalverteilung: P(X ≤ b) = F(b) („höchstens b“)
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: b | Grenze b | 115
## beispiel: normalbis(100,15,115)
## hinweis: Bei der Normalverteilung ist P(X ≤ b) = P(X < b). Eingebauter Befehl: normCdf(-∞,b,μ,σ)
Define LibPub normalbis(zzmu,zzsig,zzb)=Func
©normalbis(μ,σ,b): Normalverteilung P(X ≤ b)
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
Return normCdf(0-10^99,zzb,zzmu,zzsig)
EndFunc
