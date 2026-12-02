## name: radzugrad
## gruppe: 8
## syntax: radzugrad(w)
## kurz: Winkel vom Bogenmaß (rad) ins Gradmaß (°): w·180/π
## param: w | Winkel im Bogenmaß | pi/3
## beispiel: radzugrad(pi/3)
## hinweis: Ergebnis in Grad; Dezimalzahl: Winkel mit Punkt eingeben, z. B. 1. statt 1
Define LibPub radzugrad(zzw)=Func
©radzugrad(w): Bogenmaß in Gradmaß, w·180/π
Return zzw*180/pi
EndFunc
