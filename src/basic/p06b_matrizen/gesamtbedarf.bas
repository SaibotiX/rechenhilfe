## name: gesamtbedarf
## gruppe: 28
## syntax: gesamtbedarf(M_RZ,M_ZP)
## kurz: Zweistufige Verflechtung: Gesamtbedarfsmatrix M_RP = M_RZ·M_ZP
## param: M_RZ | Rohstoffe je Zwischenprodukt (Zeile = Rohstoff, Spalte = Z) | [1,0,0;0,1,2;0,5,1;1,1,1]
## param: M_ZP | Zwischenprodukte je Endprodukt (Zeile = Z, Spalte = Produkt) | [2,1;1,1;3,4]
## beispiel: gesamtbedarf([1,0,0;0,1,2;0,5,1;1,1,1],[2,1;1,1;3,4])
## hinweis: Eintrag in Zeile i, Spalte j = Menge von Rohstoff i für 1 Stück von Endprodukt j. Reihenfolge M_RZ·M_ZP beachten.
Define LibPub gesamtbedarf(zzmrz,zzmzp)=Func
©gesamtbedarf(M_RZ,M_ZP): Gesamtbedarfsmatrix M_RP = M_RZ·M_ZP
Local zzmo,zzd,zze
If getType(zzmrz)="NUM" Then
Return "Fehler: M_RZ muss eine Matrix sein, z. B. [1,0,0;0,1,2]"
EndIf
zzd:=dim(zzmrz)
If getType(zzd)="NUM" Then
Return "Fehler: M_RZ muss eine Matrix in eckigen Klammern sein, z. B. [1,0,0;0,1,2]"
EndIf
If getType(zzmzp)="NUM" Then
Return "Fehler: M_ZP muss eine Matrix sein, z. B. [2,1;1,1;3,4]"
EndIf
zze:=dim(zzmzp)
If getType(zze)="NUM" Then
Return "Fehler: M_ZP muss eine Matrix in eckigen Klammern sein, z. B. [2,1;1,1;3,4]"
EndIf
If zzd[2]/=zze[1] Then
zzmo:=setMode(5,1)
Return "Fehler: M_RZ hat "&string(exact(zzd[2]))&" Spalten, M_ZP hat "&string(exact(zze[1]))&" Zeilen - beide Zahlen (= Anzahl der Zwischenprodukte) müssen gleich sein"
EndIf
Return zzmrz*zzmzp
EndFunc
