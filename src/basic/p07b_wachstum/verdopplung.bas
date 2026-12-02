## name: verdopplung
## gruppe: 29
## syntax: verdopplung(μ)
## kurz: Verdopplungsdauer VD=ln(2)/μ bei Wachstum X0·e^(μ·t)
## param: μ | Wachstumsrate μ (größer als 0, Einheit 1/Zeiteinheit) | 0.25
## beispiel: verdopplung(0.25)
## hinweis: Ergebnis in der Zeiteinheit von μ (μ in 1/h → VD in h)
Define LibPub verdopplung(zzmu)=Func
©verdopplung(μ): Verdopplungsdauer VD=ln(2)/μ (μ>0)
Local zzmo
zzmo:=setMode(5,2)
If zzmu<=0 Then
Return "Fehler: μ muss größer als 0 sein (bei μ≤0 gibt es keine Verdopplung)"
EndIf
Return ln(2)/zzmu
EndFunc
