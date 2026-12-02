## name: rotation
## gruppe: 26
## syntax: rotation(r,ω)
## kurz: Kreisbewegung: Geschwindigkeit v=r·ω, Beschleunigung a=r·ω²
## param: r | Abstand von der Drehachse in m | 0.1
## param: ω | Winkelgeschwindigkeit in 1/s (3000 UpM = 100·π) | 100*pi
## beispiel: rotation(0.1,100*pi)
## hinweis: ω in 1/s (Drehzahl mit upmzuomega umrechnen); Zentrifugalkraft F = m·a mit m in kg
Define LibPub rotation(zzr,zzom)=Func
©rotation(r,ω): Kreisbewegung – v=r·ω, a=r·ω² (r in m, ω in 1/s)
If approx(zzr)<0 or approx(zzom)<0 Then
Return "Fehler: r und ω dürfen nicht negativ sein"
EndIf
Return ["Geschw. v (m/s)",zzr*zzom;"Beschl. a (m/s²)",zzr*zzom^2]
EndFunc
