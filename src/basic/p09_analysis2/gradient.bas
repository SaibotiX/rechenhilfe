## name: gradient
## gruppe: 27
## syntax: gradient(g,x,y)
## kurz: Gradient grad(g) = {gx, gy} einer Funktion g(x,y) (Bogenmaß)
## param: g | Funktionsterm in x und y, z. B. y*cos(x+y)-2*x | y*cos(x+y)-2*x
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## beispiel: gradient(y*cos(x+y)-2*x,x,y)
## hinweis: Ergebnis als Liste {gx, gy}; oft als Spaltenvektor geschrieben.
Define LibPub gradient(zzg,zzv1,zzv2)=Func
©gradient(g,x,y): Gradient {gx,gy} von g(x,y)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv1)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzq:=approx(zzv2)
If getType(zzq)="NUM" Then
Return "Fehler: y muss eine Variable ohne gespeicherten Wert sein"
EndIf
If string(zzv1)=string(zzv2) Then
Return "Fehler: x und y müssen zwei verschiedene Variablen sein"
EndIf
Return {derivative(zzg,zzv1),derivative(zzg,zzv2)}
EndFunc
