## name: wuerfel
## gruppe: 7
## syntax: wuerfel(a,V,O)
## kurz: Würfel: eine Größe angeben, die anderen beiden als x
## param: a | Kante | 3
## param: V | Volumen | x
## param: O | Oberfläche | x
## beispiel: wuerfel(3,x,x)
## hinweis: Ergebnis exakt (mit Wurzeln); Dezimalzahl: den Wert mit Punkt eingeben, z. B. 200.
Define LibPub wuerfel(zza,zzv,zzo)=Func
©wuerfel(a,V,O): Würfel – eine Größe angeben, die anderen als x
Local zzu,zzneg,zzaa,zzvv,zzoo
zzu:=0
zzneg:=0
If string(zza)="x" Then
zzu:=zzu+1
Else
If approx(zza)<=0 Then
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
If string(zza)/="x" Then
zzaa:=zza
zzvv:=zza^3
zzoo:=6*zza^2
ElseIf string(zzv)/="x" Then
zzaa:=zzv^(1/3)
zzvv:=zzv
zzoo:=6*zzaa^2
Else
zzaa:=sqrt(zzo/6)
zzvv:=zzaa^3
zzoo:=zzo
EndIf
Return ["Kante a",zzaa;"Volumen V",zzvv;"Oberfläche O",zzoo;"Raumdiagonale",zzaa*sqrt(3)]
EndFunc
