## name: kegel
## gruppe: 7
## syntax: kegel(r,h,V)
## kurz: Drehkegel: zwei Größen angeben, die gesuchte als x
## param: r | Radius | 3
## param: h | Höhe | 4
## param: V | Volumen | x
## beispiel: kegel(3,4,x)
## hinweis: Ergebnis exakt (mit π und Wurzeln); Dezimalzahl: einen Wert mit Punkt eingeben, z. B. 3.
Define LibPub kegel(zzr,zzh,zzv)=Func
©kegel(r,h,V): Drehkegel – gesuchte Größe als x eingeben
Local zzu,zzneg,zzrr,zzhh,zzvv,zzs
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
zzvv:=pi*zzr^2*zzh/3
ElseIf string(zzr)="x" Then
zzrr:=sqrt(3*zzv/(pi*zzh))
Else
zzhh:=3*zzv/(pi*zzr^2)
EndIf
zzs:=sqrt(zzhh^2+zzrr^2)
Return ["Radius r",zzrr;"Höhe h",zzhh;"Mantellinie s",zzs;"Volumen V",zzvv;"Mantel M",pi*zzrr*zzs;"Oberfläche O",pi*zzrr^2+pi*zzrr*zzs]
EndFunc
