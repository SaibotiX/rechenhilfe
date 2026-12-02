## name: zwert
## gruppe: 19
## syntax: zwert(x1,μ,σ)
## kurz: Standardisieren: z = (x − μ)/σ
## param: x1 | Wert x der Zufallsvariablen | 115
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0) | 15
## beispiel: zwert(115,100,15)
## hinweis: Mit z weiter: P(X ≤ x) = phi(z), z. B. phi(zwert(115,100,15))
Define LibPub zwert(zzx,zzmu,zzsig)=Func
©zwert(x1,μ,σ): Standardisieren z = (x−μ)/σ
Local zzmo
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
Return (zzx-zzmu)/zzsig
EndFunc
