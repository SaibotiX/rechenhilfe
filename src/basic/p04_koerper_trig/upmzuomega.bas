## name: upmzuomega
## gruppe: 26
## syntax: upmzuomega(n)
## kurz: Drehzahl n in U/min in Winkelgeschwindigkeit ω in 1/s: n·π/30
## param: n | Drehzahl in Umdrehungen pro Minute (UpM) | 3000
## beispiel: upmzuomega(3000)
## hinweis: 1 UpM = π/30 1/s; Umdrehungen pro Sekunde zuerst mit 60 multiplizieren
Define LibPub upmzuomega(zzn)=Func
©upmzuomega(n): Drehzahl n in U/min in ω in 1/s umrechnen (ω=n·π/30)
Return zzn*pi/30
EndFunc
