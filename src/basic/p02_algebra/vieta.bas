## name: vieta
## gruppe: 5
## syntax: vieta(x1,x2)
## kurz: Satz von Vieta: p und q von x²+p·x+q=0 aus den Lösungen x1, x2
## param: x1 | Erste Lösung | 2
## param: x2 | Zweite Lösung | -5
## beispiel: vieta(2,-5)
## hinweis: Es gilt x1+x2 = -p und x1·x2 = q; die Gleichung lautet x²+p·x+q=0.
Define LibPub vieta(zzx1,zzx2)=Func
©vieta(x1,x2): p=-(x1+x2) und q=x1·x2 der Gleichung x²+p·x+q=0
Local zzmo
zzmo:=setMode(4,2)
Return ["p",expand(0-(zzx1+zzx2));"q",expand(zzx1*zzx2)]
EndFunc
