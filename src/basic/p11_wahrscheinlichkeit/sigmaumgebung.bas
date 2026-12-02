## name: sigmaumgebung
## gruppe: 19
## syntax: sigmaumgebung(μ,σ)
## kurz: σ-Umgebungen μ ± σ, μ ± 2σ, μ ± 3σ und ihre Wahrscheinlichkeiten
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0) | 15
## beispiel: sigmaumgebung(100,15)
## hinweis: Gerundet: 0.683, 0.954, 0.997
Define LibPub sigmaumgebung(zzmu,zzsig)=Func
©sigmaumgebung(μ,σ): Grenzen und Wahrscheinlichkeiten der 1σ-, 2σ-, 3σ-Umgebung
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
Return ["μ-σ",zzmu-zzsig;"μ+σ",zzmu+zzsig;"P(μ-σ≤X≤μ+σ)",normCdf(0-1,1);"μ-2σ",zzmu-2*zzsig;"μ+2σ",zzmu+2*zzsig;"P(μ-2σ≤X≤μ+2σ)",normCdf(0-2,2);"μ-3σ",zzmu-3*zzsig;"μ+3σ",zzmu+3*zzsig;"P(μ-3σ≤X≤μ+3σ)",normCdf(0-3,3)]
EndFunc
