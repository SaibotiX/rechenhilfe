## name: lebensdauer
## gruppe: 29
## syntax: lebensdauer(μ)
## kurz: Mittlere Lebensdauer (mittlere Verweildauer MRT) = 1/μ
## param: μ | Zerfallsrate μ (Einheit 1/Zeiteinheit) | 0.5
## beispiel: lebensdauer(0.5)
## hinweis: Ein negatives μ wird als Betrag genommen
Define LibPub lebensdauer(zzmu)=Func
©lebensdauer(μ): mittlere Lebensdauer bzw. Verweildauer MRT = 1/μ
Local zzmo
zzmo:=setMode(5,2)
If zzmu=0 Then
Return "Fehler: μ darf nicht 0 sein"
EndIf
Return 1/abs(zzmu)
EndFunc
