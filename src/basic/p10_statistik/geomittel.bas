## name: geomittel
## gruppe: 18
## syntax: geomittel(liste)
## kurz: Geometrisches Mittel einer Liste positiver Zahlen
## param: liste | Daten, z. B. {1.03,1.03,1.0325,1.035,1.06} | {1.03,1.03,1.0325,1.035,1.06}
## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})
## hinweis: n-te Wurzel aus x1·x2·...·xn. Mittlerer Zinssatz: geomittel({1.03,1.05})-1
Define LibPub geomittel(zzl)=Func
©geomittel(liste): Geometrisches Mittel (alle Werte > 0)
Local zzmo,zzi,zzp,zzn,zzv
zzmo:=setMode(5,2)
If getType(zzl)="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {2,8}"
EndIf
zzn:=dim(zzl)
If getType(zzn)/="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {2,8}"
EndIf
If zzn<1 Then
Return "Fehler: die Liste ist leer"
EndIf
zzp:=1
For zzi,1,zzn
zzv:=approx(zzl[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
ElseIf zzv<=0 Then
Return "Fehler: alle Werte müssen größer als 0 sein"
EndIf
zzp:=zzp*zzv^(1/zzn)
EndFor
Return zzp
EndFunc
