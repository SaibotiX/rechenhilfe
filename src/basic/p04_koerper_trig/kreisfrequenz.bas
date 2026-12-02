## name: kreisfrequenz
## gruppe: 26
## syntax: kreisfrequenz(ω,T,f)
## kurz: ω=2π·f, T=1/f: eine Größe angeben, die anderen beiden als x
## param: ω | Kreisfrequenz | x
## param: T | Schwingungsdauer (Periodendauer) | x
## param: f | Frequenz | 50
## beispiel: kreisfrequenz(x,x,50)
Define LibPub kreisfrequenz(zzom,zzt,zzf)=Func
©kreisfrequenz(ω,T,f): ω=2π·f, T=1/f – eine Größe angeben, andere x
Local zzu,zzneg,zzoo,zztt,zzff
zzu:=0
zzneg:=0
If string(zzom)="x" Then
zzu:=zzu+1
Else
If approx(zzom)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
Else
If approx(zzt)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzf)="x" Then
zzu:=zzu+1
Else
If approx(zzf)<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: die gegebene Größe muss größer als 0 sein"
EndIf
If string(zzom)/="x" Then
zzoo:=zzom
zztt:=2*pi/zzom
zzff:=zzom/(2*pi)
ElseIf string(zzt)/="x" Then
zzoo:=2*pi/zzt
zztt:=zzt
zzff:=1/zzt
Else
zzoo:=2*pi*zzf
zztt:=1/zzf
zzff:=zzf
EndIf
Return ["Kreisfrequenz ω",zzoo;"Periodendauer T",zztt;"Frequenz f",zzff]
EndFunc
