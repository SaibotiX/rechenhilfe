## name: kartzupolar
## gruppe: 26
## syntax: kartzupolar(x,y)
## kurz: Kartesische Koordinaten x, y in Polarkoordinaten r und φ
## param: x | x-Koordinate | 3
## param: y | y-Koordinate | 4
## beispiel: kartzupolar(3,4)
## hinweis: φ liegt zwischen -π und π (-180° bis 180°); für den Bereich 0 bis 2·π zu einem negativen φ 2·π (360°) addieren
Define LibPub kartzupolar(zzxk,zzyk)=Func
©kartzupolar(x,y): Polarkoordinaten r und φ (rad und Grad) zum Punkt x, y
Local zzmo,zzph,zzq,zzxa,zzya
zzmo:=setMode(2,1)
zzxa:=approx(zzxk)
zzya:=approx(zzyk)
If zzxa=0 and zzya=0 Then
Return "Fehler: im Ursprung ist r = 0 und der Winkel φ nicht bestimmt"
EndIf
If zzxa>0 Then
zzph:=arctan(zzyk/zzxk)
ElseIf zzxa<0 Then
If zzya>=0 Then
zzph:=arctan(zzyk/zzxk)+pi
Else
zzph:=arctan(zzyk/zzxk)-pi
EndIf
Else
If zzya>0 Then
zzph:=pi/2
Else
zzph:=0-pi/2
EndIf
EndIf
zzq:=zzph/pi
If getType(zzq)/="NUM" Then
zzph:=approx(zzph)
zzq:=approx(zzq)
EndIf
Return ["r",sqrt(zzxk^2+zzyk^2);"φ (rad)",zzph;"φ (°)",180*zzq]
EndFunc
