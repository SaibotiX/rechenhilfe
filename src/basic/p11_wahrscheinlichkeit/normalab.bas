## name: normalab
## gruppe: 19
## syntax: normalab(μ,σ,a)
## kurz: Normalverteilung: P(X ≥ a) = 1 − F(a) („mindestens a“)
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: a | Grenze a | 115
## beispiel: normalab(100,15,115)
## hinweis: Bei der Normalverteilung ist P(X ≥ a) = P(X > a). Eingebauter Befehl: normCdf(a,∞,μ,σ)
Define LibPub normalab(zzmu,zzsig,zza)=Func
©normalab(μ,σ,a): Normalverteilung P(X ≥ a)
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
Return normCdf(zza,10^99,zzmu,zzsig)
EndFunc
