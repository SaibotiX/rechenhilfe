## name: partiell
## gruppe: 27
## syntax: partiell(g,x,y)
## kurz: Partielle Ableitungen gx und gy einer Funktion g(x,y) (Bogenmaß)
## param: g | Funktionsterm in x und y, z. B. y*cos(x+y)-2*x | y*cos(x+y)-2*x
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## beispiel: partiell(y*cos(x+y)-2*x,x,y)
## hinweis: gx = Ableitung nach der 1. Variablen, gy = nach der 2. Variablen (die andere gilt als Konstante).
Define LibPub partiell(zzg,zzv1,zzv2)=Func
©partiell(g,x,y): partielle Ableitungen gx und gy von g(x,y)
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
Return ["gx (1. Variable)",derivative(zzg,zzv1);"gy (2. Variable)",derivative(zzg,zzv2)]
EndFunc
