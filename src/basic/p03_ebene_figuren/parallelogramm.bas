## name: parallelogramm
## gruppe: 6
## syntax: parallelogramm(a,b,ha)
## kurz: Parallelogramm aus a, b und der Höhe ha: A, u, hb
## param: a | Seite a | 7
## param: b | Seite b | 5
## param: ha | Höhe auf die Seite a | 3
## beispiel: parallelogramm(7,5,3)
Define LibPub parallelogramm(zza,zzb,zzha)=Func
©parallelogramm(a,b,ha): A=a·ha, u=2·a+2·b, hb=A/b
Local zzfl
If string(zza)="x" or string(zzb)="x" or string(zzha)="x" Then
Return "Fehler: a, b und ha müssen Zahlen sein (kein x möglich)"
EndIf
If approx(zza)<=0 or approx(zzb)<=0 or approx(zzha)<=0 Then
Return "Fehler: alle Größen müssen größer als 0 sein"
EndIf
If approx(zzha)>approx(zzb) Then
Return "Fehler: die Höhe ha kann nicht größer als die Seite b sein"
EndIf
zzfl:=zza*zzha
Return ["Fläche A",zzfl;"Umfang u",2*zza+2*zzb;"Höhe hb",zzfl/zzb]
EndFunc
