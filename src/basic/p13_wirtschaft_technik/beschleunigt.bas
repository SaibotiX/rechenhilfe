## name: beschleunigt
## gruppe: 24
## syntax: beschleunigt(v,a,t,v0)
## kurz: Gleichmäßig beschleunigt v=a·t+v0 – gesuchte Größe als x
## param: v | Geschwindigkeit zur Zeit t (z. B. in m/s) | x
## param: a | Beschleunigung (z. B. in m/s², negativ = Bremsen) | 2.5
## param: t | Zeit (z. B. in s, nicht negativ) | 8
## param: v0 | Anfangsgeschwindigkeit (z. B. in m/s) | 5
## beispiel: beschleunigt(x,2.5,8,5)
## hinweis: Zeit bis zum Stillstand beim Bremsen: v = 0 und t = x, z. B. beschleunigt(0,-4,x,20).
Define LibPub beschleunigt(zzv,zza,zzt,zzv0)=Func
©beschleunigt(v,a,t,v0): v=a·t+v0 – gesuchte Größe als x eingeben
Local zzmo,zzu,zzr1,zzr2,zzr3,zzr4
zzmo:=setMode(5,2)
zzu:=0
If string(zzv)="x" Then
zzu:=zzu+1
EndIf
If string(zza)="x" Then
zzu:=zzu+1
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zzv0)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzt)/="x" Then
If zzt<0 Then
Return "Fehler: die Zeit t darf nicht negativ sein"
EndIf
EndIf
zzr1:=zzv
zzr2:=zza
zzr3:=zzt
zzr4:=zzv0
If string(zzv)="x" Then
zzr1:=zza*zzt+zzv0
ElseIf string(zza)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (a = (v-v0)/t ist dann nicht bestimmt)"
EndIf
zzr2:=(zzv-zzv0)/zzt
ElseIf string(zzt)="x" Then
If zza=0 Then
Return "Fehler: a darf nicht 0 sein (ohne Beschleunigung ändert sich v nicht)"
EndIf
zzr3:=(zzv-zzv0)/zza
If zzr3<0 Then
Return "Fehler: t = (v-v0)/a wäre negativ – die Geschwindigkeit v wird nach dem Start nicht erreicht"
EndIf
Else
zzr4:=zzv-zza*zzt
EndIf
Return ["v",zzr1;"a",zzr2;"t",zzr3;"v0",zzr4]
EndFunc
