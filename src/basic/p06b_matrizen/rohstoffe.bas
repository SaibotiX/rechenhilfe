## name: rohstoffe
## gruppe: 28
## syntax: rohstoffe(M_RZ,M_ZP,p)
## kurz: Rohstoffbedarf r = M_RZ·M_ZP·p für den Produktvektor p
## param: M_RZ | Rohstoffe je Zwischenprodukt (Zeile = Rohstoff, Spalte = Z) | [1,0,0;0,1,2;0,5,1;1,1,1]
## param: M_ZP | Zwischenprodukte je Endprodukt (Zeile = Z, Spalte = Produkt) | [2,1;1,1;3,4]
## param: p | Stückzahlen der Endprodukte als Liste | {50,30}
## beispiel: rohstoffe([1,0,0;0,1,2;0,5,1;1,1,1],[2,1;1,1;3,4],{50,30})
## hinweis: Zuerst z = M_ZP·p (Zwischenprodukte), dann r = M_RZ·z. Ergebnis: Menge je Rohstoff (Zeilen von M_RZ).
Define LibPub rohstoffe(zzmrz,zzmzp,zzp)=Func
©rohstoffe(M_RZ,M_ZP,p): Rohstoffvektor r = M_RZ·M_ZP·p (Liste)
Local zzmo,zzd,zze,zzu,zzi,zzj,zzs,zzm,zzw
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
If getType(zzp)="NUM" Then
Return "Fehler: p muss ein Vektor sein, z. B. {50,30}"
EndIf
zzd:=dim(zzp)
If getType(zzd)="NUM" Then
zzu:=zzp
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: p muss ein Vektor sein, z. B. {50,30}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzp[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zze[2] Then
zzmo:=setMode(5,1)
Return "Fehler: p braucht so viele Einträge, wie M_ZP Spalten (Endprodukte) hat ("&string(exact(zze[2]))&"), p hat "&string(exact(dim(zzu)))
EndIf
zzm:=zzmrz*zzmzp
zzw:=newList(rowDim(zzm))
For zzi,1,rowDim(zzm)
zzs:=0
For zzj,1,colDim(zzm)
zzs:=zzs+zzm[zzi,zzj]*zzu[zzj]
EndFor
zzw[zzi]:=zzs
EndFor
Return zzw
EndFunc
