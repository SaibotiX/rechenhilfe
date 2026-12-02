## name: steigung
## gruppe: 11
## syntax: steigung(α)
## kurz: Steigung k = tan(α), α in Grad (Dezimalzahl)
## param: α | Steigungswinkel in Grad (nicht 90) | 30
## beispiel: steigung(30)
## hinweis: α = 90° ist eine senkrechte Gerade und hat keine Steigung
Define LibPub steigung(zzal)=Func
©steigung(α): Steigung k = tan(α), α in Grad
Local zzmo
zzmo:=setMode(2,2)
If mod(zzal,180)=90 Then
Return "Fehler: senkrechte Gerade (α = 90°) hat keine Steigung k"
EndIf
Return approx(tan(zzal))
EndFunc
