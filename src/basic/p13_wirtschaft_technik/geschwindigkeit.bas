## name: geschwindigkeit
## gruppe: 24
## syntax: geschwindigkeit(v,s,t)
## kurz: Gleichförmige Bewegung v=s/t – gesuchte Größe als x eingeben
## param: v | Geschwindigkeit (z. B. in m/s) | x
## param: s | Weg (z. B. in m) | 150
## param: t | Zeit (z. B. in s, größer als 0) | 12
## beispiel: geschwindigkeit(x,150,12)
## hinweis: Einheiten passend wählen: m und s ergeben m/s, km und h ergeben km/h (1 m/s = 3.6 km/h).
Define LibPub geschwindigkeit(zzv,zzs,zzt)=Func
©geschwindigkeit(v,s,t): v=s/t – gesuchte Größe als x eingeben
Local zzmo,zzu,zzr1,zzr2,zzr3
zzmo:=setMode(5,2)
zzu:=0
If string(zzv)="x" Then
zzu:=zzu+1
EndIf
If string(zzs)="x" Then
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
zzr1:=zzv
zzr2:=zzs
zzr3:=zzt
If string(zzv)="x" Then
zzr1:=zzs/zzt
ElseIf string(zzs)="x" Then
zzr2:=zzv*zzt
Else
If zzv=0 Then
Return "Fehler: v darf nicht 0 sein (t = s/v ist dann nicht bestimmt)"
EndIf
zzr3:=zzs/zzv
If zzr3<=0 Then
Return "Fehler: t = s/v wäre nicht positiv (s und v brauchen dasselbe Vorzeichen, s ≠ 0)"
EndIf
EndIf
Return ["v",zzr1;"s",zzr2;"t",zzr3]
EndFunc
