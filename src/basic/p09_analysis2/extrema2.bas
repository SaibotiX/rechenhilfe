## name: extrema2
## gruppe: 27
## syntax: extrema2(g,x,y)
## kurz: Kritische Punkte von g(x,y) mit z, D und Art (Max/Min/Sattel)
## param: g | Funktionsterm in x und y, z. B. x^3-3*x+y^3-3*y | x^3-3*x+y^3-3*y
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## beispiel: extrema2(x^3-3*x+y^3-3*y,x,y)
## spalten: x | y | z | D | Art
## hinweis: Art: 1 = Maximum, -1 = Minimum, 0 = Sattelpunkt, 2 = keine Entscheidung (D = 0). D = gxx·gyy - gxy².
Define LibPub extrema2(zzg,zzv1,zzv2)=Func
©extrema2(g,x,y): kritische Punkte; Art 1=Max -1=Min 0=Sattel 2=offen
Local zzmo,zzq,zzt,zzh,zzhx,zzhy,zzhxx,zzhyy,zzhxy,zzs,zzm,zzn,zzi,zzj,zzk,zzax,zzay,zzid,zzpx,zzpy,zzz,zzexx,zzeyy,zzexy,zzd,zzdn,zzsc,zzart,zzrow,zzres
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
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
zzh:=limit(limit(zzg,zzv1,yy1),zzv2,yy2)
zzhx:=derivative(zzh,yy1)
zzhy:=derivative(zzh,yy2)
zzhxx:=derivative(zzhx,yy1)
zzhyy:=derivative(zzhy,yy2)
zzhxy:=derivative(zzhx,yy2)
zzs:=string(solve(zzhx=0 and zzhy=0,yy1,yy2))
If zzs="false" Then
Return "Keine kritischen Punkte gefunden: gx = 0 und gy = 0 hat keine reelle Lösung"
EndIf
If zzs="true" Then
Return "Jeder Punkt ist kritisch (gx = gy = 0 überall): keine einzelnen Extremstellen"
EndIf
zzm:=zeros({zzhx,zzhy},{yy1,yy2})
zzn:=rowDim(zzm)
zzax:=newList(zzn)
zzay:=newList(zzn)
zzid:=newList(zzn)
zzres:=[0,0,0,0,0]
For zzi,1,zzn
zzq:=approx(zzm[zzi,1])
zzt:=approx(zzm[zzi,2])
If getType(zzq)/="NUM" or getType(zzt)/="NUM" Then
Return "Fehler: kritische Punkte nicht als Zahlen bestimmbar (unendlich viele Punkte oder weitere Variablen in g)"
EndIf
zzax[zzi]:=zzq
zzay[zzi]:=zzt
zzid[zzi]:=zzi
EndFor
For zzi,1,zzn-1
For zzj,1,zzn-zzi
zzk:=zzid[zzj]
zzt:=zzid[zzj+1]
If zzax[zzk]>zzax[zzt] or (zzax[zzk]=zzax[zzt] and zzay[zzk]>zzay[zzt]) Then
zzid[zzj]:=zzt
zzid[zzj+1]:=zzk
EndIf
EndFor
EndFor
For zzi,1,zzn
zzk:=zzid[zzi]
zzpx:=zzm[zzk,1]
zzpy:=zzm[zzk,2]
zzz:=zzh|yy1=zzpx and yy2=zzpy
zzexx:=zzhxx|yy1=zzpx and yy2=zzpy
zzeyy:=zzhyy|yy1=zzpx and yy2=zzpy
zzexy:=zzhxy|yy1=zzpx and yy2=zzpy
zzd:=zzexx*zzeyy-zzexy^2
zzs:=string(zzz)&" "&string(zzd)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: g oder die 2. Ableitungen sind im kritischen Punkt ("&string(zzpx)&"|"&string(zzpy)&") nicht definiert"
EndIf
zzdn:=approx(zzd)
zzsc:=approx(abs(zzexx*zzeyy)+zzexy^2)
zzq:=approx(zzexx)
If getType(zzdn)/="NUM" or getType(zzsc)/="NUM" or getType(zzq)/="NUM" Then
Return "Fehler: g darf außer "&string(zzv1)&" und "&string(zzv2)&" keine weiteren Variablen enthalten"
EndIf
If abs(zzdn)<=10^(0-10)*zzsc Then
zzart:=2
ElseIf zzdn>0 Then
If zzq<0 Then
zzart:=1
Else
zzart:=0-1
EndIf
Else
zzart:=0
EndIf
zzs:=string(zzpx)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzpx:=approx(zzpx)
EndIf
zzs:=string(zzpy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzpy:=approx(zzpy)
EndIf
zzs:=string(zzz)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzz:=approx(zzz)
EndIf
zzs:=string(zzd)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzd:=zzdn
EndIf
zzrow:=[zzpx,zzpy,zzz,zzd,zzart]
zzres:=colAugment(zzres,zzrow)
EndFor
Return subMat(zzres,2)
EndFunc
