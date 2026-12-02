## name: loesegl
## gruppe: 5
## syntax: loesegl(gl,v)
## kurz: Reelle Lösungen einer Gleichung, aufsteigend sortiert
## param: gl | Gleichung, z. B. x^2-5*x+6=0 | x^2-5*x+6=0
## param: v | Variable, nach der gelöst wird | x
## beispiel: loesegl(x^2-5*x+6=0,x)
## hinweis: Ein Term ohne = wird gleich 0 gesetzt. Ergebnis: Liste der Lösungen oder ein Hinweistext.
Define LibPub loesegl(zzgl,zzv)=Func
©loesegl(gl,v): reelle Lösungen der Gleichung gl, aufsteigend sortiert
Local zzmo,zzs,zzd,zzl,zzq,zzn,zzi,zzj,zzk,zzt,zzg,zzw,zzok
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: v muss eine Variable ohne gespeicherten Wert sein, z. B. x"
EndIf
zzs:=string(zzgl)
If zzs="true" Then
Return "Jede Zahl ist Lösung (die Gleichung ist immer erfüllt)"
EndIf
If zzs="false" Then
Return "Keine Lösung (die Gleichung ist nie erfüllt)"
EndIf
If inString(zzs,"=")>0 Then
zzd:=left(zzgl)-right(zzgl)
ElseIf inString(zzs,"<")>0 or inString(zzs,">")>0 or inString(zzs,"≤")>0 or inString(zzs,"≥")>0 or inString(zzs,"≠")>0 Then
Return "Fehler: gl muss eine Gleichung sein, z. B. x^2=4 (keine Ungleichung)"
Else
zzd:=zzgl
EndIf
zzs:=string(expand(zzd))
If zzs="0" or zzs="0." Then
Return "Jede Zahl ist Lösung (die Gleichung ist immer erfüllt)"
EndIf
zzmo:=setMode(5,1)
zzl:=zeros(zzd,zzv)
zzn:=dim(zzl)
If zzn=0 Then
Return "Keine reelle Lösung"
EndIf
zzq:=approx(zzl)
zzk:=0
zzok:=0
While zzok=0 and zzk<=26
zzok:=1
For zzi,1,zzn
zzt:=zzq[zzi]
If getType(zzt)/="NUM" Then
zzok:=0
EndIf
EndFor
zzk:=zzk+1
If zzok=0 and zzk<=26 Then
zzs:=char(96+zzk)
If expr("getType("&(zzs)&")")="NONE" Then
zzgl:=expr(zzs)
zzw:=0.6183+0.1371*zzk
For zzi,1,zzn
zzt:=zzq[zzi]
zzg:=seq(zzt,zzgl,zzw,zzw)
zzq[zzi]:=zzg[1]
EndFor
EndIf
EndIf
EndWhile
If zzok=1 Then
For zzi,1,zzn-1
For zzj,1,zzn-zzi
If zzq[zzj]>zzq[zzj+1] Then
zzt:=zzq[zzj]
zzq[zzj]:=zzq[zzj+1]
zzq[zzj+1]:=zzt
zzt:=zzl[zzj]
zzl[zzj]:=zzl[zzj+1]
zzl[zzj+1]:=zzt
EndIf
EndFor
EndFor
EndIf
Return zzl
EndFunc
