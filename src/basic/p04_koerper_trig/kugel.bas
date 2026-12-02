## name: kugel
## gruppe: 7
## syntax: kugel(r,V,O)
## kurz: Kugel: eine Größe angeben, die anderen beiden als x
## param: r | Radius | 3
## param: V | Volumen | x
## param: O | Oberfläche | x
## beispiel: kugel(3,x,x)
## hinweis: Ergebnis exakt (mit π und Wurzeln); Dezimalzahl: einen Wert mit Punkt eingeben, z. B. 3.
Define LibPub kugel(zzr,zzv,zzo)=Func
©kugel(r,V,O): Kugel – eine Größe angeben, die anderen als x
Local zzu,zzneg,zzrr,zzvv,zzoo
zzu:=0
zzneg:=0
If string(zzr)="x" Then
zzu:=zzu+1
Else
If approx(zzr)<=0 Then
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
If string(zzo)="x" Then
zzu:=zzu+1
Else
If approx(zzo)<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: die gegebene Größe muss größer als 0 sein"
EndIf
If string(zzr)/="x" Then
zzrr:=zzr
zzvv:=4*pi*zzr^3/3
zzoo:=4*pi*zzr^2
ElseIf string(zzv)/="x" Then
zzrr:=(3*zzv/(4*pi))^(1/3)
zzvv:=zzv
zzoo:=4*pi*zzrr^2
Else
zzrr:=sqrt(zzo/(4*pi))
zzvv:=4*pi*zzrr^3/3
zzoo:=zzo
EndIf
Return ["Radius r",zzrr;"Durchmesser d",2*zzrr;"Volumen V",zzvv;"Oberfläche O",zzoo]
EndFunc
