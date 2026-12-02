## name: dreieckgh
## gruppe: 6
## syntax: dreieckgh(g,h,A)
## kurz: Dreieck A=g·h/2 (Seite g, zugehörige Höhe h): gesuchte Größe = x
## param: g | Grundlinie (Seite) | 6
## param: h | Höhe auf diese Seite | 4
## param: A | Flächeninhalt | x
## beispiel: dreieckgh(6,4,x)
Define LibPub dreieckgh(zzg,zzh,zzfl)=Func
©dreieckgh(g,h,A): Dreieck A=g·h/2; gesuchte Größe = x
Local zzu,zza,zzb,zzc
zzu:=0
If string(zzg)="x" Then
zzu:=zzu+1
EndIf
If string(zzh)="x" Then
zzu:=zzu+1
EndIf
If string(zzfl)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzg
zzb:=zzh
zzc:=zzfl
If string(zzfl)="x" Then
If approx(zzg)<=0 or approx(zzh)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzc:=zzg*zzh/2
ElseIf string(zzg)="x" Then
If approx(zzh)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zza:=2*zzfl/zzh
Else
If approx(zzg)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzb:=2*zzfl/zzg
EndIf
Return ["Grundlinie g",zza;"Höhe h",zzb;"Fläche A",zzc]
EndFunc
