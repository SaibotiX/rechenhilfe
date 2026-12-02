## name: zylinder
## gruppe: 7
## syntax: zylinder(r,h,V)
## kurz: Drehzylinder: zwei Größen angeben, die gesuchte als x
## param: r | Radius | 3
## param: h | Höhe | 5
## param: V | Volumen | x
## beispiel: zylinder(3,5,x)
## hinweis: Ergebnis exakt (mit π und Wurzeln); Dezimalzahl: einen Wert mit Punkt eingeben, z. B. 3.
Define LibPub zylinder(zzr,zzh,zzv)=Func
©zylinder(r,h,V): Drehzylinder – gesuchte Größe als x eingeben
Local zzu,zzneg,zzrr,zzhh,zzvv
zzu:=0
zzneg:=0
If string(zzr)="x" Then
zzu:=zzu+1
Else
If approx(zzr)<=0 Then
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
zzrr:=zzr
zzhh:=zzh
zzvv:=zzv
If string(zzv)="x" Then
zzvv:=pi*zzr^2*zzh
ElseIf string(zzr)="x" Then
zzrr:=sqrt(zzv/(pi*zzh))
Else
zzhh:=zzv/(pi*zzr^2)
EndIf
Return ["Radius r",zzrr;"Höhe h",zzhh;"Volumen V",zzvv;"Mantel M",2*pi*zzrr*zzhh;"Oberfläche O",2*pi*zzrr^2+2*pi*zzrr*zzhh]
EndFunc
