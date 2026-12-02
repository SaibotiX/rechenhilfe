## name: phi
## gruppe: 19
## syntax: phi(z)
## kurz: Standardnormalverteilung phi(z) = P(Z ≤ z)
## param: z | z-Wert, z = (x−μ)/σ | 1.96
## beispiel: phi(1.96)
## hinweis: phi ist die Verteilungsfunktion der Standardnormalverteilung (Symbol Phi). phi(−z) = 1 − phi(z); P(−z ≤ Z ≤ z) = 2·phi(z) − 1. Eingebauter Befehl: normCdf(-∞,z)
Define LibPub phi(zzz)=Func
©phi(z): Verteilungsfunktion der Standardnormalverteilung phi(z) = P(Z ≤ z)
Local zzmo
zzmo:=setMode(5,2)
Return normCdf(0-10^99,zzz)
EndFunc
