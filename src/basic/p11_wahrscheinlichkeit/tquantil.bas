## name: tquantil
## gruppe: 19
## syntax: tquantil(p,f)
## kurz: p-Quantil der t-Verteilung mit f Freiheitsgraden: t mit P(T ≤ t) = p
## param: p | Wahrscheinlichkeit P(T ≤ t), z. B. 0.975 = 1−α/2 | 0.975
## param: f | Anzahl der Freiheitsgrade, f = n−1 | 15
## beispiel: tquantil(0.975,15)
## hinweis: Für ein 95-%-Intervall p = 0.975 eingeben (1−α/2). Eingebauter Befehl: invt(p,f)
Define LibPub tquantil(zzp,zzf)=Func
©tquantil(p,f): t mit P(T ≤ t) = p, t-Verteilung mit f Freiheitsgraden
Local zzmo
zzmo:=setMode(5,2)
If zzp<=0 or zzp>=1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"
EndIf
If zzf<1 or fPart(zzf)/=0 Then
Return "Fehler: f (Freiheitsgrade) muss eine natürliche Zahl ≥ 1 sein"
EndIf
Return invt(zzp,zzf)
EndFunc
