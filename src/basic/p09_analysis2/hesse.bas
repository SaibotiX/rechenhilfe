## name: hesse
## gruppe: 27
## syntax: hesse(g,x,y)
## kurz: Hesse-Matrix der 2. partiellen Ableitungen [gxx,gxy;gyx,gyy]
## param: g | Funktionsterm in x und y, z. B. x^2*y+sin(x*y) | x^2*y+sin(x*y)
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## beispiel: hesse(x^2*y+sin(x*y),x,y)
## hinweis: Zeile 1: gxx, gxy; Zeile 2: gyx, gyy. Nach Schwarz ist gxy = gyx. D = det = gxx·gyy - gxy².
Define LibPub hesse(zzg,zzv1,zzv2)=Func
©hesse(g,x,y): Hesse-Matrix [gxx,gxy;gyx,gyy] von g(x,y)
Local zzmo,zzq,zzgx,zzgy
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
zzgx:=derivative(zzg,zzv1)
zzgy:=derivative(zzg,zzv2)
Return [derivative(zzgx,zzv1),derivative(zzgx,zzv2);derivative(zzgy,zzv1),derivative(zzgy,zzv2)]
EndFunc
