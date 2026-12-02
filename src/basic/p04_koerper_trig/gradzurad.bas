## name: gradzurad
## gruppe: 8
## syntax: gradzurad(w)
## kurz: Winkel vom Gradmaß (°) ins Bogenmaß (rad): w·π/180
## param: w | Winkel in Grad | 45
## beispiel: gradzurad(45)
## hinweis: Ergebnis exakt als Vielfaches von π; Dezimalzahl: Winkel mit Punkt eingeben, z. B. 45.
Define LibPub gradzurad(zzw)=Func
©gradzurad(w): Gradmaß in Bogenmaß, w·π/180
Return zzw*pi/180
EndFunc
