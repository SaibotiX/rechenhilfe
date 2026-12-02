## name: pyramide
## gruppe: 7
## syntax: pyramide(G,h,V)
## kurz: Pyramide V=G·h/3: zwei Größen angeben, die gesuchte als x
## param: G | Inhalt der Grundfläche | 36
## param: h | Höhe | 4
## param: V | Volumen | x
## beispiel: pyramide(36,4,x)
Define LibPub pyramide(zzg,zzh,zzv)=Func
©pyramide(G,h,V): Pyramide V=G·h/3 – gesuchte Größe als x eingeben
Local zzu,zzneg,zzgg,zzhh,zzvv
zzu:=0
zzneg:=0
If string(zzg)="x" Then
zzu:=zzu+1
Else
If approx(zzg)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzh)="x" Then
zzu:=zzu+1
Else
If approx(zzh)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzv)="x" Then
zzu:=zzu+1
Else
If approx(zzv)<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzgg:=zzg
zzhh:=zzh
zzvv:=zzv
If string(zzv)="x" Then
zzvv:=zzg*zzh/3
ElseIf string(zzg)="x" Then
zzgg:=3*zzv/zzh
Else
zzhh:=3*zzv/zzg
EndIf
Return ["Grundfläche G",zzgg;"Höhe h",zzhh;"Volumen V",zzvv]
EndFunc
