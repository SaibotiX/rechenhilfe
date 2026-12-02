## name: schiefeebene
## gruppe: 26
## syntax: schiefeebene(m,st)
## kurz: Hang mit Steigung in %: Steigungswinkel, Hangabtrieb, Normalkraft
## param: m | Masse in kg | 800
## param: st | Steigung in Prozent (17 für 17 %) | 17
## beispiel: schiefeebene(800,17)
## hinweis: Steigung als Prozentzahl ohne %-Zeichen (17, nicht 0.17); Kräfte in Newton mit g = 9.81 m/s²
Define LibPub schiefeebene(zzm,zzst)=Func
©schiefeebene(m,st): Kräfte am Hang, m in kg, Steigung st in Prozent
Local zzmo,zzw,zzfg
zzmo:=setMode(2,2)
zzmo:=setMode(5,2)
If approx(zzm)<=0 Then
Return "Fehler: die Masse m muss größer als 0 sein"
EndIf
If approx(zzst)<0 Then
Return "Fehler: die Steigung darf nicht negativ sein"
EndIf
zzw:=arctan(zzst/100)
zzfg:=zzm*9.81
Return ["Winkel δ (°)",zzw;"Gewichtskraft Fg",zzfg;"Hangabtrieb F",zzfg*sin(zzw);"Normalkraft FN",zzfg*cos(zzw)]
EndFunc
