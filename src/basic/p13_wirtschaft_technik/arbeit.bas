## name: arbeit
## gruppe: 24
## syntax: arbeit(W,F,s)
## kurz: Arbeit W=F·s – gesuchte Größe als x eingeben
## param: W | Arbeit (in J = N·m) | x
## param: F | Kraft in Wegrichtung (in N) | 3000
## param: s | Weg (in m) | 40
## beispiel: arbeit(x,3000,40)
## hinweis: SI-Einheiten: F in N und s in m ergeben W in J (Joule).
Define LibPub arbeit(zzw,zzf,zzs)=Func
©arbeit(W,F,s): Arbeit W=F·s – gesuchte Größe als x eingeben
Local zzmo,zzu,zzr1,zzr2,zzr3
zzmo:=setMode(5,2)
zzu:=0
If string(zzw)="x" Then
zzu:=zzu+1
EndIf
If string(zzf)="x" Then
zzu:=zzu+1
EndIf
If string(zzs)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zzr1:=zzw
zzr2:=zzf
zzr3:=zzs
If string(zzw)="x" Then
zzr1:=zzf*zzs
ElseIf string(zzf)="x" Then
If zzs=0 Then
Return "Fehler: s darf nicht 0 sein (F = W/s ist dann nicht bestimmt)"
EndIf
zzr2:=zzw/zzs
Else
If zzf=0 Then
Return "Fehler: F darf nicht 0 sein (s = W/F ist dann nicht bestimmt)"
EndIf
zzr3:=zzw/zzf
EndIf
Return ["W",zzr1;"F",zzr2;"s",zzr3]
EndFunc
