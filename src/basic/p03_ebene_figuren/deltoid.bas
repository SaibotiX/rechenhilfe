## name: deltoid
## gruppe: 6
## syntax: deltoid(e,f,A)
## kurz: Deltoid (Drachenviereck) A=e·f/2: gesuchte Größe = x
## param: e | Diagonale e | 14
## param: f | Diagonale f | 24
## param: A | Flächeninhalt | x
## beispiel: deltoid(14,24,x)
## hinweis: Die Formel gilt auch für die Raute (Diagonalen stehen normal aufeinander)
Define LibPub deltoid(zze,zzf,zzfl)=Func
©deltoid(e,f,A): Deltoid A=e·f/2; gesuchte Größe = x
Local zzu,zza,zzb,zzc
zzu:=0
If string(zze)="x" Then
zzu:=zzu+1
EndIf
If string(zzf)="x" Then
zzu:=zzu+1
EndIf
If string(zzfl)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zze
zzb:=zzf
zzc:=zzfl
If string(zzfl)="x" Then
If approx(zze)<=0 or approx(zzf)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzc:=zze*zzf/2
ElseIf string(zze)="x" Then
If approx(zzf)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zza:=2*zzfl/zzf
Else
If approx(zze)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzb:=2*zzfl/zze
EndIf
Return ["Diagonale e",zza;"Diagonale f",zzb;"Fläche A",zzc]
EndFunc
