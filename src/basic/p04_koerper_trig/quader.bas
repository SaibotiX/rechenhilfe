## name: quader
## gruppe: 7
## syntax: quader(a,b,c,V)
## kurz: Quader: drei Größen angeben, die gesuchte als x
## param: a | Kante a | 2
## param: b | Kante b | 3
## param: c | Kante c | 4
## param: V | Volumen | x
## beispiel: quader(2,3,4,x)
Define LibPub quader(zza,zzb,zzc,zzv)=Func
©quader(a,b,c,V): Quader – gesuchte Größe als x eingeben
Local zzu,zzneg,zzaa,zzbb,zzcc,zzvv
zzu:=0
zzneg:=0
If string(zza)="x" Then
zzu:=zzu+1
Else
If approx(zza)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzb)="x" Then
zzu:=zzu+1
Else
If approx(zzb)<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzc)="x" Then
zzu:=zzu+1
Else
If approx(zzc)<=0 Then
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
zzaa:=zza
zzbb:=zzb
zzcc:=zzc
zzvv:=zzv
If string(zzv)="x" Then
zzvv:=zza*zzb*zzc
ElseIf string(zza)="x" Then
zzaa:=zzv/(zzb*zzc)
ElseIf string(zzb)="x" Then
zzbb:=zzv/(zza*zzc)
Else
zzcc:=zzv/(zza*zzb)
EndIf
Return ["Kante a",zzaa;"Kante b",zzbb;"Kante c",zzcc;"Volumen V",zzvv;"Oberfläche O",2*(zzaa*zzbb+zzaa*zzcc+zzbb*zzcc);"Raumdiagonale",sqrt(zzaa^2+zzbb^2+zzcc^2)]
EndFunc
