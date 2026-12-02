## name: leistung
## gruppe: 24
## syntax: leistung(P,W,t)
## kurz: Leistung P=W/t – gesuchte Größe als x eingeben
## param: P | Leistung (in W = J/s) | x
## param: W | Arbeit (in J) | 120000
## param: t | Zeit (in s, größer als 0) | 8
## beispiel: leistung(x,120000,8)
## hinweis: SI-Einheiten: W in J und t in s ergeben P in W (Watt).
Define LibPub leistung(zzp,zzw,zzt)=Func
©leistung(P,W,t): Leistung P=W/t – gesuchte Größe als x eingeben
Local zzmo,zzu,zzr1,zzr2,zzr3
zzmo:=setMode(5,2)
zzu:=0
If string(zzp)="x" Then
zzu:=zzu+1
EndIf
If string(zzw)="x" Then
zzu:=zzu+1
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzt)/="x" Then
If zzt<=0 Then
Return "Fehler: die Zeit t muss größer als 0 sein"
EndIf
EndIf
zzr1:=zzp
zzr2:=zzw
zzr3:=zzt
If string(zzp)="x" Then
zzr1:=zzw/zzt
ElseIf string(zzw)="x" Then
zzr2:=zzp*zzt
Else
If zzp=0 Then
Return "Fehler: P darf nicht 0 sein (t = W/P ist dann nicht bestimmt)"
EndIf
zzr3:=zzw/zzp
If zzr3<=0 Then
Return "Fehler: t = W/P wäre nicht positiv (W und P brauchen dasselbe Vorzeichen, W ≠ 0)"
EndIf
EndIf
Return ["P",zzr1;"W",zzr2;"t",zzr3]
EndFunc
