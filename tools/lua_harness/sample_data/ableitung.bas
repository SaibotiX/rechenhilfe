## name: ableitung
## gruppe: 16
## syntax: ableitung(f,x)
## kurz: 1. Ableitung von f nach x (rechnet im Bogenmaß)
## param: f | Funktionsterm, z. B. x^2*sin(x) | x^2*sin(x)
## param: x | Variable | x
## beispiel: ableitung(x^2*sin(x),x)
Define LibPub ableitung(zzf,zzv)=Func
©ableitung(f,x): 1. Ableitung von f nach x (Bogenmaß)
Local zzmo
zzmo:=setMode(2,1)
Return derivative(zzf,zzv)
EndFunc
