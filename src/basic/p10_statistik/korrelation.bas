## name: korrelation
## gruppe: 20
## syntax: korrelation(xliste,yliste)
## kurz: Korrelationskoeffizient r nach Pearson
## param: xliste | x-Werte als Liste | {1,2,3,4,5}
## param: yliste | y-Werte als Liste (gleich lang) | {2.1,3.9,6.2,7.8,10.1}
## beispiel: korrelation({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1})
## hinweis: -1 ≤ r ≤ 1; r nahe 1 bzw. -1 = starker linearer Zusammenhang, r nahe 0 = kein linearer Zusammenhang
Define LibPub korrelation(zzx,zzy)=Func
©korrelation(xliste,yliste): Korrelationskoeffizient r nach Pearson
Local zzmo,zzn,zzi,zzv,zzmx,zzmy,zzr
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
Return "Fehler: alle x-Werte sind gleich, r ist nicht definiert"
EndIf
If max(zzy)=min(zzy) Then
Return "Fehler: alle y-Werte sind gleich, r ist nicht definiert"
EndIf
zzmx:=sum(zzx)/zzn
zzmy:=sum(zzy)/zzn
zzr:=sum((zzx-zzmx)*(zzy-zzmy))/sqrt(sum((zzx-zzmx)^2)*sum((zzy-zzmy)^2))
If zzr>1 Then
zzr:=1
ElseIf zzr<0-1 Then
zzr:=0-1
EndIf
Return zzr
EndFunc
