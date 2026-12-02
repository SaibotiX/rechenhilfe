## name: normalvert
## gruppe: 19
## syntax: normalvert(μ,σ,a,b)
## kurz: Normalverteilung N(μ;σ²): P(a ≤ X ≤ b)
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: a | untere Grenze | 85
## param: b | obere Grenze (a ≤ b) | 115
## beispiel: normalvert(100,15,85,115)
## hinweis: Üblich ist die Schreibweise N(μ;σ²) – hier σ eingeben, nicht σ². P(X ≤ b): normalbis, P(X ≥ a): normalab. Eingebauter Befehl: normCdf(a,b,μ,σ)
Define LibPub normalvert(zzmu,zzsig,zza,zzb)=Func
©normalvert(μ,σ,a,b): Normalverteilung P(a ≤ X ≤ b)
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zza>zzb Then
Return "Fehler: a darf nicht größer als b sein (zuerst untere, dann obere Grenze)"
EndIf
Return normCdf(zza,zzb,zzmu,zzsig)
EndFunc
