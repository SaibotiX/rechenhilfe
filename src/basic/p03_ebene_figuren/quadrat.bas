## name: quadrat
## gruppe: 6
## syntax: quadrat(a,A,u)
## kurz: Quadrat: eine Größe angeben, die anderen beiden als x
## param: a | Seite a | 5
## param: A | Flächeninhalt | x
## param: u | Umfang | x
## beispiel: quadrat(5,x,x)
Define LibPub quadrat(zza,zzfl,zzu)=Func
©quadrat(a,A,u): Quadrat – eine Größe angeben, die anderen als x
Local zzk,zzv,zzs
zzk:=0
If string(zza)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If string(zzu)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If string(zza)/="x" Then
zzv:=zza
ElseIf string(zzfl)/="x" Then
zzv:=zzfl
Else
zzv:=zzu
EndIf
If approx(zzv)<=0 Then
Return "Fehler: die gegebene Größe muss größer als 0 sein"
EndIf
If string(zza)/="x" Then
zzs:=zza
ElseIf string(zzfl)/="x" Then
zzs:=sqrt(zzfl)
Else
zzs:=zzu/4
EndIf
Return ["Seite a",zzs;"Fläche A",zzs^2;"Umfang u",4*zzs;"Diagonale",zzs*sqrt(2)]
EndFunc
