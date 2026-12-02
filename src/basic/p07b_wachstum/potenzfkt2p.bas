## name: potenzfkt2p
## gruppe: 29
## syntax: potenzfkt2p(x1,y1,x2,y2)
## kurz: Potenzfunktion y=a·x^b durch zwei Punkte: a und b
## param: x1 | x-Wert des 1. Punktes (größer als 0) | 9
## param: y1 | y-Wert des 1. Punktes | 9
## param: x2 | x-Wert des 2. Punktes (größer als 0, nicht gleich x1) | 25
## param: y2 | y-Wert des 2. Punktes (gleiches Vorzeichen wie y1) | 15
## beispiel: potenzfkt2p(9,9,25,15)
## hinweis: b=ln(y2/y1)/ln(x2/x1), a=y1/x1^b; a ist der Wert bei x=1
Define LibPub potenzfkt2p(zzx1,zzy1,zzx2,zzy2)=Func
©potenzfkt2p(x1,y1,x2,y2): y=a·x^b durch zwei Punkte – liefert a und b
Local zzmo,zzb
zzmo:=setMode(5,2)
If zzx1<=0 or zzx2<=0 Then
Return "Fehler: x1 und x2 müssen größer als 0 sein"
EndIf
If zzx1=zzx2 Then
Return "Fehler: x1 und x2 dürfen nicht gleich sein"
EndIf
If zzy1*zzy2<=0 Then
Return "Fehler: y1 und y2 müssen dasselbe Vorzeichen haben und dürfen nicht 0 sein"
EndIf
zzb:=ln(zzy2/zzy1)/ln(zzx2/zzx1)
Return ["a",zzy1/zzx1^zzb;"b",zzb]
EndFunc
