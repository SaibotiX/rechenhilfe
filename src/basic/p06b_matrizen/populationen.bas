## name: populationen
## gruppe: 28
## syntax: populationen(L,p0,k)
## kurz: Tabelle der Populationen p0, p1, …, pk mit Gesamtzahl
## param: L | Leslie- oder Übergangsmatrix (quadratisch) | [0,1;1,1]
## param: p0 | Anfangspopulation als Liste | {0,1}
## param: k | Anzahl der Perioden (ganze Zahl ab 0) | 5
## beispiel: populationen([0,1;1,1],{0,1},5)
## hinweis: Eine Zeile je Periode. Spalten: Periode k, Klasse 1 … Klasse n (Einträge von p_k), zuletzt die Summe (Gesamtpopulation).
Define LibPub populationen(zzl,zzp0,zzk)=Func
©populationen(L,p0,k): Zeilen k, Klassen von p_k, Summe (k = 0 … k)
Local zzmo,zzd,zzn,zzu,zzi,zzj,zzt,zzs,zzw,zze,zzr,zzm
If getType(zzl)="NUM" Then
Return "Fehler: L muss eine quadratische Matrix sein, z. B. [0,1;1,1]"
EndIf
zzd:=dim(zzl)
If getType(zzd)="NUM" Then
Return "Fehler: L muss eine quadratische Matrix in eckigen Klammern sein, z. B. [0,1;1,1]"
EndIf
If zzd[1]/=zzd[2] Then
zzmo:=setMode(5,1)
Return "Fehler: L muss quadratisch sein (L ist "&string(exact(zzd[1]))&" × "&string(exact(zzd[2]))&")"
EndIf
zzn:=zzd[1]
If getType(zzp0)="NUM" Then
Return "Fehler: p0 muss ein Vektor sein, z. B. {0,1}"
EndIf
zzd:=dim(zzp0)
If getType(zzd)="NUM" Then
zzu:=zzp0
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: p0 muss ein Vektor sein, z. B. {0,1}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zzp0[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=zzn Then
zzmo:=setMode(5,1)
Return "Fehler: p0 braucht so viele Einträge, wie L Zeilen hat ("&string(exact(zzn))&")"
EndIf
If getType(zzk)/="NUM" Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 5"
EndIf
If zzk<0 Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 5"
EndIf
If fPart(zzk)/=0 Then
Return "Fehler: k muss eine ganze Zahl ab 0 sein, z. B. 5"
EndIf
zzr:=[0]
For zzi,1,zzn
zze:=zzu[zzi]
zzr:=augment(zzr,[zze])
EndFor
zze:=sum(zzu)
zzm:=augment(zzr,[zze])
For zzt,1,zzk
zzw:=newList(zzn)
For zzi,1,zzn
zzs:=0
For zzj,1,zzn
zzs:=zzs+zzl[zzi,zzj]*zzu[zzj]
EndFor
zzw[zzi]:=zzs
EndFor
zzu:=zzw
zzr:=[zzt]
For zzi,1,zzn
zze:=zzu[zzi]
zzr:=augment(zzr,[zze])
EndFor
zze:=sum(zzu)
zzm:=colAugment(zzm,augment(zzr,[zze]))
EndFor
Return zzm
EndFunc
