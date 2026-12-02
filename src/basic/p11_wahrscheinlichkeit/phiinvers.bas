## name: phiinvers
## gruppe: 19
## syntax: phiinvers(p)
## kurz: Umkehrung der Standardnormalverteilung: z mit phi(z) = p
## param: p | Wahrscheinlichkeit P(Z ≤ z), zwischen 0 und 1 | 0.975
## beispiel: phiinvers(0.975)
## hinweis: Symmetrisch P(−z ≤ Z ≤ z) = 95 % → phiinvers(0.975) ≈ 1.960. Eingebauter Befehl: invNorm(p)
Define LibPub phiinvers(zzp)=Func
©phiinvers(p): z mit phi(z) = P(Z ≤ z) = p (Quantil der Standardnormalvert.)
Local zzmo
zzmo:=setMode(5,2)
If zzp<=0 or zzp>=1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"
EndIf
Return invNorm(zzp)
EndFunc
