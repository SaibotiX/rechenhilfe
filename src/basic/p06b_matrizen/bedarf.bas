## name: bedarf
## gruppe: 28
## syntax: bedarf(M,p)
## kurz: Bedarfsvektor M·p (z. B. Zwischenprodukte z = M_ZP·p)
## param: M | Bedarfsmatrix: Zeile = Zwischenprodukt/Rohstoff, Spalte = Produkt | [2,4,5;1,3,0;0,2,6;3,4,4]
## param: p | Stückzahlen der Produkte als Liste, z. B. {1500,1200,500} | {1500,1200,500}
## beispiel: bedarf([2,4,5;1,3,0;0,2,6;3,4,4],{1500,1200,500})
## hinweis: Eintrag in Zeile i, Spalte j = Bedarf an Zwischenprodukt i für 1 Stück von Produkt j. Ergebnis: Bedarf je Zeile.
Define LibPub bedarf(zzm,zzp)=Func
©bedarf(M,p): Bedarfsvektor M·p (Zeilen von M = benötigte Güter)
Local zzmo,zzd,zzr,zzc,zzu,zzi,zzj,zzs,zzw
If getType(zzm)="NUM" Then
Return "Fehler: M muss eine Matrix sein, z. B. [2,1;1,1;3,4]"
EndIf
zzd:=dim(zzm)
If getType(zzd)="NUM" Then
Return "Fehler: M muss eine Matrix in eckigen Klammern sein, z. B. [2,1;1,1;3,4]"
EndIf
zzr:=zzd[1]
zzc:=zzd[2]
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
If dim(zzu)/=zzc Then
zzmo:=setMode(5,1)
Return "Fehler: p braucht so viele Einträge, wie M Spalten (Produkte) hat ("&string(exact(zzc))&"), p hat "&string(exact(dim(zzu)))
EndIf
zzw:=newList(zzr)
For zzi,1,zzr
zzs:=0
For zzj,1,zzc
zzs:=zzs+zzm[zzi,zzj]*zzu[zzj]
EndFor
zzw[zzi]:=zzs
EndFor
Return zzw
EndFunc
