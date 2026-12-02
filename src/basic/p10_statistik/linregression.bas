## name: linregression
## gruppe: 20
## syntax: linregression(xliste,yliste)
## kurz: Regressionsgerade f(x)=k·x+d, Korrelation r und Summen X, Y, Q, Z
## param: xliste | x-Werte als Liste | {1,2,3,4,5}
## param: yliste | y-Werte als Liste (gleich lang) | {2.1,3.9,6.2,7.8,10.1}
## beispiel: linregression({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1})
## hinweis: Rechenweg: X=Σx, Y=Σy, Q=Σx², Z=Σx·y, k=(n·Z-X·Y)/(n·Q-X²), d=(Q·Y-X·Z)/(n·Q-X²)
Define LibPub linregression(zzx,zzy)=Func
©linregression(xliste,yliste): Regressionsgerade y=k·x+d, r, r², X, Y, Q, Z
Local zzmo,zzn,zzi,zzv,zza,zzb,zzq,zzz,zzmx,zzmy,zzsx,zzsy,zzxy,zzk,zzd,zzr,zzr2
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
zza:=sum(zzx)
zzb:=sum(zzy)
zzq:=sum(zzx^2)
zzz:=sum(zzx*zzy)
zzmx:=zza/zzn
zzmy:=zzb/zzn
If max(zzy)=min(zzy) Then
zzmy:=zzy[1]
EndIf
zzsx:=sum((zzx-zzmx)^2)
zzxy:=sum((zzx-zzmx)*(zzy-zzmy))
zzk:=zzxy/zzsx
zzd:=zzmy-zzk*zzmx
If max(zzy)=min(zzy) Then
zzr:="nicht definiert (alle y gleich)"
zzr2:=zzr
Else
zzsy:=sum((zzy-zzmy)^2)
zzr:=zzxy/sqrt(zzsx*zzsy)
If zzr>1 Then
zzr:=1
ElseIf zzr<0-1 Then
zzr:=0-1
EndIf
zzr2:=zzr^2
EndIf
Return ["Steigung k",zzk;"Abschnitt d",zzd;"Korrelation r",zzr;"Bestimmtheit r²",zzr2;"n",zzn;"X = Σx",zza;"Y = Σy",zzb;"Q = Σx²",zzq;"Z = Σx·y",zzz;"Mittelwert x",zzmx;"Mittelwert y",zzmy]
EndFunc
