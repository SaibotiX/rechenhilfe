## name: teilen
## gruppe: 25
## syntax: teilen(g,v)
## kurz: Teilt die Gesamtmenge g im Verhältnis der Liste v, z. B. 1 : 4
## param: g | Gesamtmenge (Strecke, Masse, Volumen ...) | 100
## param: v | Verhältniszahlen als Liste, z. B. {1,4} für 1 : 4 | {1,4}
## beispiel: teilen(100,{1,4})
## hinweis: Auch für a : b : c, z. B. teilen(28,{1,4,9}). Ergebnis: die Teile in der Reihenfolge der Liste
Define LibPub teilen(zzg,zzv)=Func
©teilen(g,v): teilt g im Verhältnis der Liste v, z. B. teilen(100,{1,4})
Local zzi,zzs,zzr,zzq,zzfl
If left(string(zzv),1)/="{" Then
Return "Fehler: v als Liste eingeben, z. B. {1,4}"
EndIf
If dim(zzv)<1 Then
Return "Fehler: die Liste der Verhältniszahlen ist leer"
EndIf
For zzi,1,dim(zzv)
If zzv[zzi]<0 Then
Return "Fehler: Verhältniszahlen dürfen nicht negativ sein"
EndIf
EndFor
zzs:=sum(zzv)
If zzs=0 Then
Return "Fehler: die Summe der Verhältniszahlen darf nicht 0 sein"
EndIf
zzr:=zzg*zzv/zzs
zzfl:=0
For zzi,1,dim(zzr)
zzq:=zzr[zzi]
If getType(zzq)="NUM" Then
If fPart(zzq)/=0 Then
zzfl:=1
EndIf
EndIf
EndFor
If zzfl=1 Then
Return approx(zzr)
EndIf
Return zzr
EndFunc
