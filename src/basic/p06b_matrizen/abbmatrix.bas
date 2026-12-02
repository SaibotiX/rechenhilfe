## name: abbmatrix
## gruppe: 28
## syntax: abbmatrix(f,v)
## kurz: Funktionsmatrix einer linearen Abbildung aus ihren Komponenten
## param: f | Komponenten als Liste, z. B. {2*x+y,-2*x+3*y,-x} | {2*x+y,-2*x+3*y,-x}
## param: v | Variablen als Liste, z. B. {x,y} | {x,y}
## beispiel: abbmatrix({2*x+y,-2*x+3*y,-x},{x,y})
## hinweis: Spalte j = Bild des j-ten Einheitsvektors = Koeffizienten der j-ten Variablen. Die Variablen dürfen keinen Wert haben.
Define LibPub abbmatrix(zzfl,zzvl)=Func
©abbmatrix(f,v): Funktionsmatrix der linearen Abbildung f (Variablen v)
Local zzmo,zzl,zzm,zzn,zzi,zzj,zzk,zzq,zze,zzc,zzt,zzr,zzs
zzmo:=setMode(2,1)
If left(string(zzfl),1)/="{" Then
Return "Fehler: f muss eine Liste der Komponenten sein, z. B. {2*x+y,-2*x+3*y,-x}"
EndIf
If left(string(zzvl),1)/="{" Then
Return "Fehler: v muss eine Liste der Variablen sein, z. B. {x,y}"
EndIf
zzl:=zzvl
zzm:=dim(zzfl)
zzn:=dim(zzl)
For zzj,1,zzn
zzq:=zzl[zzj]
If getType(zzq)="NUM" Then
zzmo:=setMode(5,1)
Return "Fehler: v darf nur Variablen ohne gespeicherten Wert enthalten, z. B. {x,y} (Eintrag "&string(exact(zzj))&" ist eine Zahl)"
EndIf
EndFor
zzvl:=zzl[1]
zzc:=derivative(zzfl,zzvl)
zze:=zzc[1]
zzr:=[zze]
For zzi,2,zzm
zze:=zzc[zzi]
zzr:=colAugment(zzr,[zze])
EndFor
For zzj,2,zzn
zzvl:=zzl[zzj]
zzc:=derivative(zzfl,zzvl)
zze:=zzc[1]
zzt:=[zze]
For zzi,2,zzm
zze:=zzc[zzi]
zzt:=colAugment(zzt,[zze])
EndFor
zzr:=augment(zzr,zzt)
EndFor
For zzi,1,zzm
For zzj,1,zzn
zze:=zzr[zzi,zzj]
For zzk,1,zzn
zzvl:=zzl[zzk]
zzq:=derivative(zze,zzvl)
If getType(zzq)/="NUM" Then
zzmo:=setMode(5,1)
Return "Fehler: Komponente "&string(exact(zzi))&" ist nicht linear (keine Potenzen, Produkte oder Funktionen der Variablen erlaubt)"
EndIf
If zzq/=0 Then
zzmo:=setMode(5,1)
Return "Fehler: Komponente "&string(exact(zzi))&" ist nicht linear (keine Potenzen, Produkte oder Funktionen der Variablen erlaubt)"
EndIf
EndFor
EndFor
zzs:=zzfl[zzi]
For zzj,1,zzn
zzs:=zzs-zzr[zzi,zzj]*zzl[zzj]
EndFor
zzs:=expand(zzs)
If getType(zzs)/="NUM" Then
zzmo:=setMode(5,1)
Return "Fehler: Komponente "&string(exact(zzi))&" hat den Summanden "&string(zzs)&" ohne Variable aus v - keine lineare Abbildung"
EndIf
If zzs/=0 Then
zzmo:=setMode(5,1)
Return "Fehler: Komponente "&string(exact(zzi))&" hat den konstanten Summanden "&string(zzs)&" - keine lineare Abbildung"
EndIf
EndFor
Return zzr
EndFunc
