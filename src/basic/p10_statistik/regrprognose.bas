## name: regrprognose
## gruppe: 20
## syntax: regrprognose(xliste,yliste,x0)
## kurz: Prognosewert f(x0)=k·x0+d der Regressionsgeraden
## param: xliste | x-Werte als Liste | {1,2,3,4,5}
## param: yliste | y-Werte als Liste (gleich lang) | {2.1,3.9,6.2,7.8,10.1}
## param: x0 | Stelle für die Prognose | 6
## beispiel: regrprognose({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},6)
## hinweis: Mit x0 = x erhält man die Regressionsfunktion k·x+d als Term
Define LibPub regrprognose(zzx,zzy,zzx0)=Func
©regrprognose(xliste,yliste,x0): Prognose k·x0+d der Regressionsgeraden
Local zzmo,zzn,zzi,zzv,zzmx,zzmy,zzk,zzd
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
EndIf
zzv:=approx(zzy[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
EndIf
EndFor
If max(zzx)=min(zzx) Then
Return "Fehler: alle x-Werte sind gleich, es gibt keine Regressionsgerade"
EndIf
zzmx:=sum(zzx)/zzn
zzmy:=sum(zzy)/zzn
If max(zzy)=min(zzy) Then
zzmy:=zzy[1]
EndIf
zzk:=sum((zzx-zzmx)*(zzy-zzmy))/sum((zzx-zzmx)^2)
zzd:=zzmy-zzk*zzmx
Return zzk*zzx0+zzd
EndFunc
