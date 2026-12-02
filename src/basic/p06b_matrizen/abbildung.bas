## name: abbildung
## gruppe: 28
## syntax: abbildung(M,v)
## kurz: Bild f(v) = M·v einer linearen Abbildung mit Funktionsmatrix M
## param: M | Funktionsmatrix, z. B. [2,1;-2,3;-1,0] | [2,1;-2,3;-1,0]
## param: v | Vektor als Liste, z. B. {5,-2} (auch {x,y,z}) | {5,-2}
## beispiel: abbildung([2,1;-2,3;-1,0],{5,-2})
## hinweis: v braucht so viele Komponenten, wie M Spalten hat. Mit v = {x,y,z} erhält man die Abbildung komponentenweise.
Define LibPub abbildung(zzm,zzv)=Func
©abbildung(M,v): Bild f(v) = M·v der linearen Abbildung (Liste)
Local zzmo,zzd,zzr,zzc,zzu,zzi,zzj,zzs,zzw
If getType(zzm)="NUM" Then
Return "Fehler: M muss eine Matrix sein, z. B. [2,1;-2,3;-1,0]"
EndIf
zzd:=dim(zzm)
If getType(zzd)="NUM" Then
Return "Fehler: M muss eine Matrix in eckigen Klammern sein, z. B. [2,1;-2,3;-1,0]"
EndIf
zzr:=zzd[1]
zzc:=zzd[2]
If getType(zzv)="NUM" Then
Return "Fehler: v muss ein Vektor sein, z. B. {5,-2}"
EndIf
zzd:=dim(zzv)
If getType(zzd)="NUM" Then
zzu:=zzv
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: v muss ein Vektor sein, z. B. {5,-2}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzv[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzc Then
zzmo:=setMode(5,1)
Return "Fehler: v muss so viele Komponenten haben wie M Spalten hat ("&string(exact(zzc))&"), v hat "&string(exact(dim(zzu)))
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
