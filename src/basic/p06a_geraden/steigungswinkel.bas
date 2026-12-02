## name: steigungswinkel
## gruppe: 11
## syntax: steigungswinkel(k)
## kurz: Steigungswinkel α = arctan(k) in Grad (Dezimalzahl)
## param: k | Steigung der Geraden | 2
## beispiel: steigungswinkel(2)
## hinweis: fallende Gerade (k<0): negativer Winkel zwischen -90° und 0°
Define LibPub steigungswinkel(zzk)=Func
©steigungswinkel(k): Steigungswinkel α = arctan(k) in Grad
Local zzmo
zzmo:=setMode(2,2)
Return approx(arctan(zzk))
EndFunc
