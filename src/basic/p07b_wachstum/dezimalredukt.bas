## name: dezimalredukt
## gruppe: 29
## syntax: dezimalredukt(μ)
## kurz: Dezimalreduktionsdauer D=ln(10)/μ (Abnahme um eine Zehnerpotenz)
## param: μ | Zerfallsrate μ (Einheit 1/Zeiteinheit) | 0.5
## beispiel: dezimalredukt(0.5)
## hinweis: In der Zeit D sterben 90 % der Keime ab. Ein negatives μ wird als Betrag genommen
Define LibPub dezimalredukt(zzmu)=Func
©dezimalredukt(μ): Dezimalreduktionsdauer D=ln(10)/μ
Local zzmo
zzmo:=setMode(5,2)
If zzmu=0 Then
Return "Fehler: μ darf nicht 0 sein"
EndIf
Return ln(10)/abs(zzmu)
EndFunc
