## name: konfintliste
## gruppe: 19
## syntax: konfintliste(liste,γ)
## kurz: Konfidenzintervall für μ aus einer Datenliste (σ unbekannt, t-Vert.)
## param: liste | Stichprobe als Liste | {10.2,9.8,10.5,10.1,9.9,10.4,10.0,10.3}
## param: γ | Konfidenzniveau γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: konfintliste({10.2,9.8,10.5,10.1,9.9,10.4,10.0,10.3},0.95)
## hinweis: Mittelwert xquer und s(n−1) (Teiler n−1) werden aus der Liste berechnet; t mit f = n−1 Freiheitsgraden
Define LibPub konfintliste(zzl,zzga)=Func
©konfintliste(liste,γ): Konfidenzintervall xquer ± t·s/√n aus einer Datenliste
Local zzmo,zzn,zzi,zzv,zzxq,zzs,zzal,zzt,zzh
zzmo:=setMode(5,2)
If getType(zzl)="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzn:=dim(zzl)
If getType(zzn)/="NUM" Then
Return "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If zzn<2 Then
Return "Fehler: mindestens 2 Werte nötig"
EndIf
For zzi,1,zzn
zzv:=approx(zzl[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Liste darf nur reelle Zahlen enthalten"
EndIf
EndFor
If zzga<=0 or zzga>=1 Then
Return "Fehler: γ muss zwischen 0 und 1 liegen (z. B. 0.95 oder 95%)"
EndIf
zzxq:=sum(zzl)/zzn
zzs:=sqrt(sum((zzl-zzxq)^2)/(zzn-1))
If zzs=0 Then
Return "Fehler: alle Werte sind gleich (s = 0), kein Konfidenzintervall möglich"
EndIf
If zzga<0.5 Then
zzal:=zzga
Else
zzal:=1-zzga
EndIf
zzt:=invt(1-zzal/2,zzn-1)
zzh:=zzt*zzs/sqrt(zzn)
Return ["n",zzn;"Mittelwert",zzxq;"Std.abw. s(n-1)",zzs;"γ = 1-α",1-zzal;"α",zzal;"f = n-1",zzn-1;"t(1-α/2)",zzt;"untere Grenze",zzxq-zzh;"obere Grenze",zzxq+zzh;"halbe Breite",zzh]
EndFunc
