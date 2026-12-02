## name: omegazuupm
## gruppe: 26
## syntax: omegazuupm(ω)
## kurz: Winkelgeschwindigkeit ω in 1/s in Drehzahl in U/min: ω·30/π
## param: ω | Winkelgeschwindigkeit in 1/s | 100*pi
## beispiel: omegazuupm(100*pi)
Define LibPub omegazuupm(zzom)=Func
©omegazuupm(ω): ω in 1/s in Drehzahl in U/min umrechnen (n=ω·30/π)
Return zzom*30/pi
EndFunc
