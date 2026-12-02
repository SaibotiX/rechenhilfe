## name: kreis
## gruppe: 6
## syntax: kreis(r,A,u)
## kurz: Kreis: eine Größe angeben, die anderen beiden als x
## param: r | Radius | 5
## param: A | Flächeninhalt | x
## param: u | Umfang | x
## beispiel: kreis(5,x,x)
Define LibPub kreis(zzr,zzfl,zzu)=Func
©kreis(r,A,u): Kreis – eine Größe angeben, die anderen als x
Local zzk,zzrr
zzk:=0
If string(zzr)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If string(zzu)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x"
EndIf
If string(zzr)/="x" Then
zzrr:=zzr
ElseIf string(zzfl)/="x" Then
zzrr:=sqrt(zzfl/pi)
Else
zzrr:=zzu/(2*pi)
EndIf
Return ["Radius r",zzrr;"Durchmesser d",2*zzrr;"Fläche A",pi*zzrr^2;"Umfang u",2*pi*zzrr]
EndFunc
