## name: heron
## gruppe: 6
## syntax: heron(a,b,c)
## kurz: Dreiecksfläche aus den drei Seiten (Heron'sche Flächenformel)
## param: a | Seite a | 13
## param: b | Seite b | 14
## param: c | Seite c | 15
## beispiel: heron(13,14,15)
Define LibPub heron(zza,zzb,zzc)=Func
©heron(a,b,c): Dreiecksfläche A=√(s·(s-a)·(s-b)·(s-c)), s=(a+b+c)/2
Local zzva,zzvb,zzvc,zzs
If string(zza)="x" or string(zzb)="x" or string(zzc)="x" Then
Return "Fehler: a, b und c müssen Zahlen sein (kein x möglich; Dreieck lösen: dreieck)"
EndIf
zzva:=approx(zza)
zzvb:=approx(zzb)
zzvc:=approx(zzc)
If zzva<=0 or zzvb<=0 or zzvc<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
If zzva>zzvb+zzvc or zzvb>zzva+zzvc or zzvc>zzva+zzvb Then
Return "Fehler: kein Dreieck möglich (eine Seite ist länger als die beiden anderen zusammen)"
EndIf
If zzva=zzvb+zzvc or zzvb=zzva+zzvc or zzvc=zzva+zzvb Then
Return "Fehler: Dreieck ist entartet (eine Seite ist genau so lang wie die beiden anderen zusammen, Fläche 0)"
EndIf
zzs:=(zza+zzb+zzc)/2
Return sqrt(zzs*(zzs-zza)*(zzs-zzb)*(zzs-zzc))
EndFunc
