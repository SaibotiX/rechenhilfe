## name: geomittel
## gruppe: 18
## syntax: geomittel(liste)
## kurz: Geometrisches Mittel einer Liste positiver Zahlen
## param: liste | Daten, z. B. {1.03,1.03,1.0325,1.035,1.06} | {1.03,1.03,1.0325,1.035,1.06}
## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})
Define LibPub geomittel(zzl)=Func
©geomittel(liste): Geometrisches Mittel (alle Werte > 0)
Local zzi,zzp,zzn
zzn:=dim(zzl)
zzp:=1
For zzi,1,zzn
If zzl[zzi]<=0 Then
Return "Fehler: alle Werte müssen größer als 0 sein"
EndIf
zzp:=zzp*zzl[zzi]
EndFor
Return zzp^(1/zzn)
EndFunc
