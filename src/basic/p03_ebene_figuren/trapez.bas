## name: trapez
## gruppe: 6
## syntax: trapez(a,c,h,A)
## kurz: Trapez A=(a+c)·h/2 (a, c parallel): gesuchte Größe = x
## param: a | Parallelseite a | 10
## param: c | Parallelseite c | 6
## param: h | Höhe h | 4
## param: A | Flächeninhalt | x
## beispiel: trapez(10,6,4,x)
Define LibPub trapez(zza,zzc,zzh,zzfl)=Func
©trapez(a,c,h,A): Trapez A=(a+c)·h/2; gesuchte Größe = x
Local zzu,zzsa,zzsc,zzsh,zzsf
zzu:=0
If string(zza)="x" Then
zzu:=zzu+1
EndIf
If string(zzc)="x" Then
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
zzsa:=zza
zzsc:=zzc
zzsh:=zzh
zzsf:=zzfl
If string(zzfl)="x" Then
If approx(zza)<=0 or approx(zzc)<=0 or approx(zzh)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzsf:=(zza+zzc)*zzh/2
ElseIf string(zzh)="x" Then
If approx(zza)<=0 or approx(zzc)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzsh:=2*zzfl/(zza+zzc)
ElseIf string(zza)="x" Then
If approx(zzc)<=0 or approx(zzh)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzsa:=2*zzfl/zzh-zzc
If approx(zzsa)<=0 Then
Return "Fehler: kein Trapez möglich (A ist zu klein: es muss A > c·h/2 gelten)"
EndIf
Else
If approx(zza)<=0 or approx(zzh)<=0 or approx(zzfl)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
zzsc:=2*zzfl/zzh-zza
If approx(zzsc)<=0 Then
Return "Fehler: kein Trapez möglich (A ist zu klein: es muss A > a·h/2 gelten)"
EndIf
EndIf
Return ["Seite a",zzsa;"Seite c",zzsc;"Höhe h",zzsh;"Fläche A",zzsf;"Mittellinie m",(zzsa+zzsc)/2]
EndFunc
