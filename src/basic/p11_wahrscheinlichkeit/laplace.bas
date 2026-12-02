## name: laplace
## gruppe: 19
## syntax: laplace(g,m)
## kurz: Laplace-Wahrscheinlichkeit P(A) = günstige / mögliche Ausgänge
## param: g | Anzahl der für A günstigen Ausgänge | 6
## param: m | Anzahl der möglichen Ausgänge | 36
## beispiel: laplace(6,36)
## hinweis: Nur für gleich wahrscheinliche Ausgänge. Ergebnis als Bruch; Dezimalzahl mit approx(laplace(6,36))
Define LibPub laplace(zzg,zzm)=Func
©laplace(g,m): Laplace-Wahrscheinlichkeit P(A) = g/m (günstige/mögliche)
If zzm<=0 or fPart(zzm)/=0 Then
Return "Fehler: m (mögliche Ausgänge) muss eine natürliche Zahl größer als 0 sein"
EndIf
If zzg<0 or fPart(zzg)/=0 Then
Return "Fehler: g (günstige Ausgänge) muss eine natürliche Zahl sein (0, 1, 2, …)"
EndIf
If zzg>zzm Then
Return "Fehler: g darf nicht größer als m sein (günstige ≤ mögliche Ausgänge)"
EndIf
Return zzg/zzm
EndFunc
