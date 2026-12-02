## name: rechteck
## gruppe: 6
## syntax: rechteck(a,b,A,u)
## kurz: Rechteck: zwei Größen angeben, die anderen beiden als x
## param: a | Seite a | 8
## param: b | Seite b | 3
## param: A | Flächeninhalt | x
## param: u | Umfang | x
## beispiel: rechteck(8,3,x,x)
## hinweis: Sind nur A und u gegeben, ist a die längere Seite (a ≥ b). Dezimalwert: ctrl+enter bzw. approx(...)
Define LibPub rechteck(zza,zzb,zzfl,zzu)=Func
©rechteck(a,b,A,u): Rechteck – zwei Größen angeben, die anderen als x
Local zzk,zzsa,zzsb,zzsf,zzsu,zzd
zzk:=0
If string(zza)="x" Then
zzk:=zzk+1
EndIf
If string(zzb)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If string(zzu)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau zwei Größen angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If string(zza)/="x" Then
If approx(zza)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
EndIf
If string(zzb)/="x" Then
If approx(zzb)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
EndIf
If string(zzfl)/="x" Then
If approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
EndIf
If string(zzu)/="x" Then
If approx(zzu)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
EndIf
zzsa:=zza
zzsb:=zzb
zzsf:=zzfl
zzsu:=zzu
If string(zza)/="x" Then
If string(zzb)/="x" Then
zzsf:=zza*zzb
zzsu:=2*zza+2*zzb
ElseIf string(zzfl)/="x" Then
zzsb:=zzfl/zza
zzsu:=2*zza+2*zzsb
Else
zzsb:=zzu/2-zza
If approx(zzsb)<=0 Then
Return "Fehler: kein Rechteck möglich (der Umfang u muss größer als 2·a sein)"
EndIf
zzsf:=zza*zzsb
EndIf
ElseIf string(zzb)/="x" Then
If string(zzfl)/="x" Then
zzsa:=zzfl/zzb
zzsu:=2*zzsa+2*zzb
Else
zzsa:=zzu/2-zzb
If approx(zzsa)<=0 Then
Return "Fehler: kein Rechteck möglich (der Umfang u muss größer als 2·b sein)"
EndIf
zzsf:=zzsa*zzb
EndIf
Else
zzd:=zzu^2/16-zzfl
If approx(zzd)<0 Then
Return "Fehler: kein Rechteck möglich (es muss u² ≥ 16·A gelten)"
EndIf
zzsa:=zzu/4+sqrt(zzd)
zzsb:=zzu/4-sqrt(zzd)
EndIf
Return ["Seite a",zzsa;"Seite b",zzsb;"Fläche A",zzsf;"Umfang u",zzsu;"Diagonale",sqrt(zzsa^2+zzsb^2)]
EndFunc
