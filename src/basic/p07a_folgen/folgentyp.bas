## name: folgentyp
## gruppe: 13
## syntax: folgentyp(liste)
## kurz: Arithmetisch oder geometrisch? d bzw. q, Gesetz, nächstes Glied
## param: liste | die ersten Glieder (mindestens 3), beginnend mit dem 1. Glied | {1,2,4,8,16,32}
## beispiel: folgentyp({1,2,4,8,16,32})
## hinweis: Das 1. Listenelement gilt als Glied Nummer n = 1. Dezimalzahlen werden mit 10 Stellen Genauigkeit verglichen
Define LibPub folgentyp(zzl)=Func
©folgentyp(liste): arithmetisch/geometrisch? d oder q, Gesetz, nächstes Glied
Local zzn,zzt,zzh,zzi,zzm,zzar,zzge,zzd,zzq,zza,zzs,zzw
If getType(zzl)="NUM" Then
Return "Fehler: bitte eine Liste angeben, z. B. {3,7,11,15}"
EndIf
zzn:=dim(zzl)
If getType(zzn)/="NUM" Then
Return "Fehler: bitte eine Liste angeben, z. B. {3,7,11,15}"
EndIf
If zzn<3 Then
Return "Fehler: mindestens 3 Glieder angeben"
EndIf
zzt:=approx(zzl)
For zzi,1,zzn
zzh:=zzt[zzi]
If getType(zzh)/="NUM" Then
Return "Fehler: die Liste darf nur Zahlen enthalten"
EndIf
EndFor
zzm:=max(abs(zzt))
zzd:=zzl[2]-zzl[1]
zzar:=1
For zzi,2,zzn-1
If abs(approx(zzl[zzi+1]-zzl[zzi]-zzd))>10^(0-10)*zzm Then
zzar:=0
EndIf
EndFor
zzq:=1
zzge:=1
For zzi,1,zzn
If zzt[zzi]=0 Then
zzge:=0
EndIf
EndFor
If zzge=1 Then
zzq:=zzl[2]/zzl[1]
For zzi,2,zzn-1
If abs(approx(zzl[zzi+1]/zzl[zzi]-zzq))>10^(0-10)*abs(approx(zzq)) Then
zzge:=0
EndIf
EndFor
EndIf
zza:=zzl[1]
If zzar=1 and zzge=1 Then
Return ["Typ","konstant (arithmetisch mit d = 0 und geometrisch mit q = 1)";"d",0;"q",1;"Gesetz an =",string(zza);"nächstes Glied",zza]
EndIf
If zzar=1 Then
zzs:=string(zza)
If approx(zzd)<0 Then
zzh:=0-zzd
zzs:=(zzs)&"-(n-1)·"
Else
zzh:=zzd
zzs:=(zzs)&"+(n-1)·"
EndIf
If getType(zzh)="NUM" Then
zzs:=(zzs)&string(zzh)
Else
zzs:=(zzs)&"("&string(zzh)&")"
EndIf
Return ["Typ","arithmetisch";"d",zzd;"a1",zza;"Gesetz an =",zzs;"nächstes Glied",zzl[zzn]+zzd]
EndIf
If zzge=1 Then
If getType(zza)="NUM" Then
zzs:=string(zza)
Else
zzs:="("&string(zza)&")"
EndIf
zzw:=approx(zzq)
If getType(zzq)="NUM" and zzw>0 and fPart(zzw)=0 Then
zzs:=(zzs)&"·"&string(zzq)&"^(n-1)"
Else
zzs:=(zzs)&"·("&string(zzq)&")^(n-1)"
EndIf
Return ["Typ","geometrisch";"q",zzq;"b1",zza;"Gesetz bn =",zzs;"nächstes Glied",zzl[zzn]*zzq]
EndIf
zzs:="nicht alle Glieder ≠ 0"
If zzt[1]/=0 Then
zzh:=1
For zzi,1,zzn
If zzt[zzi]=0 Then
zzh:=0
EndIf
EndFor
If zzh=1 Then
zzw:=newList(zzn-1)
For zzi,1,zzn-1
zzw[zzi]:=zzl[zzi+1]/zzl[zzi]
EndFor
zzs:=string(zzw)
EndIf
EndIf
Return ["Typ","weder arithmetisch noch geometrisch";"Differenzen",string(deltaList(zzl));"Quotienten",zzs]
EndFunc
