## name: fehlerquadrate
## gruppe: 20
## syntax: fehlerquadrate(xliste,yliste,k,d)
## kurz: Fehlerquadratsumme F(k,d) = Σ(k·x+d-y)² einer Geraden y=k·x+d
## param: xliste | x-Werte als Liste | {1,2,3,4,5}
## param: yliste | y-Werte als Liste (gleich lang) | {2.1,3.9,6.2,7.8,10.1}
## param: k | Steigung der Geraden | 2
## param: d | Abschnitt der Geraden | 0
## beispiel: fehlerquadrate({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},2,0)
## hinweis: Die Regressionsgerade hat die kleinste Summe. Mit k und d als Buchstaben erhält man F(k,d) als Term
Define LibPub fehlerquadrate(zzx,zzy,zzk,zzd)=Func
©fehlerquadrate(xliste,yliste,k,d): Summe der Quadrate (k·x+d-y)²
Local zzn,zzi,zzv,zzf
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
If zzn<1 Then
Return "Fehler: die Listen sind leer"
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
zzf:=sum((zzk*zzx+zzd-zzy)^2)
If getType(zzf)="NUM" Then
Return zzf
EndIf
Return expand(zzf)
EndFunc
