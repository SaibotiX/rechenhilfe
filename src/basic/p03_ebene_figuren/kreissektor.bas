## name: kreissektor
## gruppe: 6
## syntax: kreissektor(r,α,b,A)
## kurz: Kreissektor und Kreisbogen: zwei Größen angeben, die anderen x
## param: r | Radius | 6
## param: α | Mittelpunktswinkel in Grad (ohne °) | 60
## param: b | Bogenlänge | x
## param: A | Fläche des Sektors | x
## beispiel: kreissektor(6,60,x,x)
## hinweis: α in Grad ohne °-Zeichen eingeben (0 < α ≤ 360)
Define LibPub kreissektor(zzr,zzal,zzb,zzfl)=Func
©kreissektor(r,α,b,A): Kreissektor – zwei Größen angeben, Rest x; α in Grad
Local zzk,zzsr,zzsw,zzsb,zzsf
zzk:=0
If string(zzr)="x" Then
zzk:=zzk+1
EndIf
If string(zzal)="x" Then
zzk:=zzk+1
EndIf
If string(zzb)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau zwei Größen angeben, die anderen zwei als x (x darf keinen Wert haben)"
EndIf
If string(zzr)/="x" Then
If approx(zzr)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
EndIf
If string(zzal)/="x" Then
If inString(string(zzal),"π")>0 Then
Return "Fehler: α in Grad ohne °-Zeichen eingeben (z.B. 60 statt 60°)"
EndIf
If approx(zzal)<=0 or approx(zzal)>360 Then
Return "Fehler: α muss größer als 0° und höchstens 360° sein"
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
zzsr:=zzr
zzsw:=zzal
zzsb:=zzb
zzsf:=zzfl
If string(zzr)/="x" Then
If string(zzal)/="x" Then
zzsb:=pi*zzr*zzal/180
zzsf:=pi*zzr^2*zzal/360
ElseIf string(zzb)/="x" Then
zzsw:=approx(180*zzb/(pi*zzr))
zzsf:=zzb*zzr/2
Else
zzsb:=2*zzfl/zzr
zzsw:=approx(360*zzfl/(pi*zzr^2))
EndIf
ElseIf string(zzal)/="x" Then
If string(zzb)/="x" Then
zzsr:=180*zzb/(pi*zzal)
zzsf:=zzb*zzsr/2
Else
zzsr:=sqrt(360*zzfl/(pi*zzal))
zzsb:=pi*zzsr*zzal/180
EndIf
Else
zzsr:=2*zzfl/zzb
zzsw:=approx(180*zzb/(pi*zzsr))
EndIf
If zzsw>360 Then
Return "Fehler: kein Kreissektor möglich (α wäre größer als 360°)"
EndIf
Return ["Radius r",zzsr;"Winkel α (°)",zzsw;"Bogen b",zzsb;"Fläche A",zzsf]
EndFunc
