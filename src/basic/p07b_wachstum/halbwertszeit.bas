## name: halbwertszeit
## gruppe: 29
## syntax: halbwertszeit(μ)
## kurz: Halbwertszeit HWZ=ln(2)/μ bei Zerfall y0·e^(−μ·t)
## param: μ | Zerfallsrate μ (Zerfallskonstante, Einheit 1/Zeiteinheit) | 0.05
## beispiel: halbwertszeit(0.05)
## hinweis: Ein negatives μ (Schreibweise y=a·e^(μ·x) mit μ<0) wird als Betrag genommen
Define LibPub halbwertszeit(zzmu)=Func
©halbwertszeit(μ): Halbwertszeit HWZ=ln(2)/μ (Zerfall y0·e^(−μ·t))
Local zzmo
zzmo:=setMode(5,2)
If zzmu=0 Then
Return "Fehler: μ darf nicht 0 sein"
EndIf
Return ln(2)/abs(zzmu)
EndFunc
