## name: saettigung
## gruppe: 23
## syntax: saettigung(pN,x)
## kurz: Sättigungsmenge: Liste der x > 0 mit pN(x) = 0
## param: pN | Preisfunktion der Nachfrage pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: saettigung(120-6*x,x)
## hinweis: Ergebnis als Dezimalzahlen, aufsteigend sortiert.
Define LibPub saettigung(zzpn,zzv)=Func
©saettigung(pN,x): Sättigungsmenge: x > 0 mit pN(x)=0
Local zzmo,zzq,zzs,zzl,zzn,zzi,zzj,zzx,zzc,zzr,zzt
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzs:=string(zzpn)
If zzs="0" or zzs="0." Then
Return "Fehler: pN(x) = 0 für alle x – keine Preisfunktion"
EndIf
zzl:=zeros(zzpn,zzv)
zzn:=dim(zzl)
zzc:=0
zzr:={0}
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>0 Then
zzc:=zzc+1
If zzc=1 Then
zzr:={zzx}
Else
zzr:=augment(zzr,{zzx})
EndIf
EndIf
EndFor
If zzc=0 Then
Return "Keine Sättigungsmenge: pN(x) = 0 hat keine Lösung x > 0"
EndIf
For zzi,1,zzc-1
For zzj,1,zzc-zzi
If zzr[zzj]>zzr[zzj+1] Then
zzt:=zzr[zzj]
zzr[zzj]:=zzr[zzj+1]
zzr[zzj+1]:=zzt
EndIf
EndFor
EndFor
Return zzr
EndFunc
