## name: zentrifuge
## gruppe: 26
## syntax: zentrifuge(Δρ,d,eta,r,ω)
## kurz: Zentrifuge: Absetzgeschwindigkeit v=Δρ·d²/(18·eta)·r·ω², RZB
## param: Δρ | Dichteunterschied Teilchen minus Flüssigkeit in kg/m³ | 50
## param: d | Partikeldurchmesser in m | 0.000001
## param: eta | dynamische Viskosität in N·s/m² | 0.001
## param: r | Radius der Zentrifuge in m | 0.1
## param: ω | Winkelgeschwindigkeit in 1/s (3000 UpM = 100·π) | 100*pi
## beispiel: zentrifuge(50,0.000001,0.001,0.1,100*pi)
## hinweis: Eingaben in SI-Einheiten; v in m/s und zusätzlich in μm/s; v Schwerefeld = Sinkgeschwindigkeit bei g = 9.81 m/s²
Define LibPub zentrifuge(zzdr,zzd,zzeta,zzr,zzom)=Func
©zentrifuge(Δρ,d,eta,r,ω): Absetzgeschwindigkeit in der Zentrifuge, RZB
Local zzmo,zza,zzk
zzmo:=setMode(5,2)
If approx(zzd)<=0 or approx(zzeta)<=0 Then
Return "Fehler: d und eta müssen größer als 0 sein"
EndIf
If approx(zzr)<0 or approx(zzom)<0 Then
Return "Fehler: r und ω dürfen nicht negativ sein"
EndIf
zza:=zzr*zzom^2
zzk:=zzdr*zzd^2/(18*zzeta)
Return ["v Zentrifuge",zzk*zza;"v Zentr. (μm/s)",zzk*zza*10^6;"Beschl. a (m/s²)",zza;"RZB",zza/9.81;"v Schwerefeld",zzk*9.81;"v Schw. (μm/s)",zzk*9.81*10^6]
EndFunc
