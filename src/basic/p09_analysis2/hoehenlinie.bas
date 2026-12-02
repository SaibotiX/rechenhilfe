## name: hoehenlinie
## gruppe: 27
## syntax: hoehenlinie(g,x,y,c)
## kurz: Höhenlinie g(x,y) = c nach y aufgelöst (Liste der Lösungsäste)
## param: g | Funktionsterm in x und y, z. B. -x^2-2*y^2+5 | -x^2-2*y^2+5
## param: x | 1. Variable | x
## param: y | 2. Variable, nach der aufgelöst wird | y
## param: c | Höhe c (Wert von g auf der Linie) | 2
## beispiel: hoehenlinie(-x^2-2*y^2+5,x,y,2)
## hinweis: Ergebnis: Liste der Äste y = ..., z. B. {-√(…),√(…)}. Ein Punkt (x0|y0) liegt auf der Linie, wenn g(x0,y0) = c.
Define LibPub hoehenlinie(zzg,zzv1,zzv2,zzc)=Func
©hoehenlinie(g,x,y,c): Höhenlinie g(x,y)=c nach y aufgelöst
Local zzmo,zzq,zzl,zzm,zzn,zzi,zzj,zzk,zzt,zzw,zzok,zzval,zzpt,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv1)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzq:=approx(zzv2)
If getType(zzq)="NUM" Then
Return "Fehler: y muss eine Variable ohne gespeicherten Wert sein"
EndIf
If string(zzv1)=string(zzv2) Then
Return "Fehler: x und y müssen zwei verschiedene Variablen sein"
EndIf
If string(derivative(zzg,zzv2))="0" Then
Return "Fehler: g hängt nicht von "&string(zzv2)&" ab und lässt sich nicht nach "&string(zzv2)&" auflösen"
EndIf
zzm:=zeros(zzg-zzc,zzv2)
zzn:=0
zzl:={0}
For zzi,1,dim(zzm)
If string(zzm[zzi])/="undef" Then
zzn:=zzn+1
zzl:=augment(zzl,{zzm[zzi]})
EndIf
EndFor
If zzn=0 Then
Return "Keine Lösung gefunden: g = c hat keine reelle Lösung oder ist nicht nach "&string(zzv2)&" auflösbar"
EndIf
zzl:=mid(zzl,2)
If zzn=1 Then
Return zzl
EndIf
zzmo:=setMode(4,2)
zzpt:={0.3183,1.2071,0-0.7071,2.5326,0-1.9134,4.1,0-3.3}
zzval:=newList(zzn)
zzok:=0
zzj:=1
While zzok=0 and zzj<=7
zzok:=1
For zzi,1,zzn
If zzok=1 Then
zzw:=limit(zzl[zzi],zzv1,zzpt[zzj])
zzq:=approx(zzw)
zzt:=approx(abs(zzw))
If getType(zzq)/="NUM" and getType(zzt)="NUM" Then
zzok:=0
EndIf
zzk:=1
While zzok=1 and getType(zzq)/="NUM" and zzk<=26
zzs:=char(96+zzk)
If expr("getType("&(zzs)&")")="NONE" Then
zzg:=expr(zzs)
zzt:=seq(zzw,zzg,0.6183+0.1371*zzk,0.6183+0.1371*zzk)
zzw:=zzt[1]
zzq:=approx(zzw)
EndIf
zzk:=zzk+1
EndWhile
If getType(zzq)="NUM" Then
zzval[zzi]:=zzq
Else
zzok:=0
EndIf
EndIf
EndFor
zzj:=zzj+1
EndWhile
If zzok=1 Then
For zzi,1,zzn-1
For zzj,1,zzn-zzi
If zzval[zzj]>zzval[zzj+1] Then
zzt:=zzval[zzj]
zzval[zzj]:=zzval[zzj+1]
zzval[zzj+1]:=zzt
zzw:=zzl[zzj]
zzl[zzj]:=zzl[zzj+1]
zzl[zzj+1]:=zzw
EndIf
EndFor
EndFor
EndIf
Return zzl
EndFunc
