## name: wertetabelle2
## gruppe: 27
## syntax: wertetabelle2(g,x,y,xliste,yliste)
## kurz: Funktionstabelle von g(x,y): Spalten = x-Werte, Zeilen = y-Werte
## param: g | Funktionsterm in x und y, z. B. -x^2-2*y^2+5 | -x^2-2*y^2+5
## param: x | 1. Variable (ihre Werte stehen in der 1. Zeile) | x
## param: y | 2. Variable (ihre Werte stehen in der 1. Spalte) | y
## param: xliste | x-Werte als Liste | {-3,-2,-1,0,1,2,3}
## param: yliste | y-Werte als Liste | {-2,-1,0,1,2}
## beispiel: wertetabelle2(-x^2-2*y^2+5,x,y,{-3,-2,-1,0,1,2,3},{-2,-1,0,1,2})
## hinweis: 1. Zeile = x-Werte, 1. Spalte = y-Werte, links oben undef. undef = nicht definiert/nicht reell.
Define LibPub wertetabelle2(zzg,zzv1,zzv2,zzl1,zzl2)=Func
©wertetabelle2(g,x,y,xliste,yliste): Funktionstabelle g(x,y)
Local zzmo,zzq,zzh,zzn1,zzn2,zzi,zzj,zzm,zzr,zzw,zzs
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
If left(string(zzl1),1)/="{" or left(string(zzl2),1)/="{" Then
Return "Fehler: xliste und yliste müssen Listen sein, z. B. {-1,0,1}"
EndIf
zzn1:=dim(zzl1)
zzn2:=dim(zzl2)
For zzi,1,zzn1
zzq:=approx(zzl1[zzi])
If getType(zzq)/="NUM" Then
Return "Fehler: xliste darf nur Zahlen enthalten"
EndIf
EndFor
For zzj,1,zzn2
zzq:=approx(zzl2[zzj])
If getType(zzq)/="NUM" Then
Return "Fehler: yliste darf nur Zahlen enthalten"
EndIf
EndFor
zzh:=limit(limit(zzg,zzv1,yy1),zzv2,yy2)
zzmo:=setMode(4,2)
zzm:=[undef]
For zzi,1,zzn1
zzm:=augment(zzm,[zzl1[zzi]])
EndFor
For zzj,1,zzn2
zzr:=[zzl2[zzj]]
For zzi,1,zzn1
zzw:=zzh|yy1=zzl1[zzi] and yy2=zzl2[zzj]
zzs:=string(zzw)
If zzs="undef" or inString(zzs,"∞")>0 Then
zzw:=undef
Else
zzq:=approx(zzw)
If getType(zzq)="NUM" Then
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzw:=zzq
EndIf
Else
zzq:=approx(abs(zzw))
If getType(zzq)="NUM" Then
zzw:=undef
Else
Return "Fehler: g darf außer "&string(zzv1)&" und "&string(zzv2)&" keine weiteren Variablen enthalten"
EndIf
EndIf
EndIf
zzr:=augment(zzr,[zzw])
EndFor
zzm:=colAugment(zzm,zzr)
EndFor
Return zzm
EndFunc
