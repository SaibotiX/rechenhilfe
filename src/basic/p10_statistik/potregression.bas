## name: potregression
## gruppe: 29
## syntax: potregression(xliste,yliste)
## kurz: Potenz-Regression y = a·x^b (Gerade lg y = lg a + b·lg x)
## param: xliste | x-Werte als Liste (alle > 0) | {2,8}
## param: yliste | y-Werte als Liste (alle > 0) | {12,192}
## beispiel: potregression({2,8},{12,192})
## hinweis: Gerade durch (lg x, lg y): lg y = lg a + b·lg x. Bei 2 Punkten exakt durch beide Punkte
Define LibPub potregression(zzx,zzy)=Func
©potregression(xliste,yliste): y = a·x^b durch Regression von lg y auf lg x
Local zzmo,zzn,zzi,zzv,zzu,zzl,zzmx,zzmy,zzsx,zzxy,zzk,zzd,zza,zzr
zzmo:=setMode(5,2)
If getType(zzx)="NUM" Then
Return "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzn:=dim(zzx)
If getType(zzn)/="NUM" Then
Return "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If getType(zzy)="NUM" Then
Return "Fehler: die y-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzv:=dim(zzy)
If getType(zzv)/="NUM" Then
Return "Fehler: die y-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If zzv/=zzn Then
Return "Fehler: x-Liste und y-Liste müssen gleich lang sein"
EndIf
If zzn<2 Then
Return "Fehler: mindestens 2 Wertepaare nötig"
EndIf
For zzi,1,zzn
zzv:=approx(zzx[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die x-Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die x-Werte dürfen nur reelle Zahlen enthalten"
ElseIf zzv<=0 Then
Return "Fehler: alle x-Werte müssen größer als 0 sein (lg x)"
EndIf
zzv:=approx(zzy[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
ElseIf zzv<=0 Then
Return "Fehler: alle y-Werte müssen größer als 0 sein (lg y)"
EndIf
EndFor
If max(zzx)=min(zzx) Then
Return "Fehler: alle x-Werte sind gleich, es gibt keine Regression"
EndIf
zzu:=log(zzx,10)
zzl:=log(zzy,10)
zzmx:=sum(zzu)/zzn
zzmy:=sum(zzl)/zzn
If max(zzy)=min(zzy) Then
zzmy:=zzl[1]
EndIf
zzsx:=sum((zzu-zzmx)^2)
zzxy:=sum((zzu-zzmx)*(zzl-zzmy))
zzk:=zzxy/zzsx
zzd:=zzmy-zzk*zzmx
zza:=10^zzd
If max(zzy)=min(zzy) Then
Return ["a",zza;"b (Exponent)",zzk;"r (lg x u. lg y)","nicht definiert (alle y gleich)"]
EndIf
zzr:=zzxy/sqrt(zzsx*sum((zzl-zzmy)^2))
If zzr>1 Then
zzr:=1
ElseIf zzr<0-1 Then
zzr:=0-1
EndIf
Return ["a",zza;"b (Exponent)",zzk;"r (lg x u. lg y)",zzr]
EndFunc
