## name: normalinfo
## gruppe: 19
## syntax: normalinfo(μ,σ,x1)
## kurz: Normalverteilung an der Stelle x1: z, P(X ≤ x1), P(X ≥ x1), f(x1)
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0, nicht die Varianz σ²) | 15
## param: x1 | Stelle x1 | 115
## beispiel: normalinfo(100,15,115)
## hinweis: P(X ≤ x1) = F(x1) = phi(z) mit z = (x1−μ)/σ. Die Dichte f(x1) ist KEINE Wahrscheinlichkeit
Define LibPub normalinfo(zzmu,zzsig,zzx)=Func
©normalinfo(μ,σ,x1): z, P(X ≤ x1), P(X ≥ x1), Dichte f(x1)
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
Return ["z = (x1-μ)/σ",(zzx-zzmu)/zzsig;"P(X≤x1)",normCdf(0-10^99,zzx,zzmu,zzsig);"P(X≥x1)",normCdf(zzx,10^99,zzmu,zzsig);"Dichte f(x1)",normPdf(zzx,zzmu,zzsig)]
EndFunc
