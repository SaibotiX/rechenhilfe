## name: nullstellen
## gruppe: 16
## syntax: nullstellen(f,x)
## kurz: Liste der reellen Nullstellen von f (f(x) = 0), aufsteigend sortiert
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable | x
## beispiel: nullstellen(x^2-x-1,x)
## hinweis: Bei periodischen Funktionen steht n1 für eine beliebige ganze Zahl. Bogenmaß.
Define LibPub nullstellen(zzf,zzv)=Func
©nullstellen(f,x): reelle Nullstellen von f, aufsteigend sortiert
Local zzmo,zzq,zzs,zzl,zzk,zzn,zzi,zzj,zzt,zzok
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzs:=string(zzf)
If inString(zzs,"=")>0 Then
Return "Fehler: f muss ein Term sein, keine Gleichung (für Gleichungen: loesegl)"
EndIf
zzq:=approx(zzf)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return "Jede Zahl ist Nullstelle (f ist die Nullfunktion)"
EndIf
Return "Keine Nullstellen: f ist konstant "&string(zzf)
EndIf
zzl:=zeros(zzf,zzv)
zzn:=dim(zzl)
If zzn=0 Then
Return "Keine reellen Nullstellen"
EndIf
zzk:=approx(zzl)
zzok:=1
For zzi,1,zzn
zzt:=zzk[zzi]
If getType(zzt)/="NUM" Then
zzok:=0
EndIf
EndFor
If zzok=1 Then
For zzi,1,zzn-1
For zzj,1,zzn-zzi
If zzk[zzj]>zzk[zzj+1] Then
zzt:=zzk[zzj]
zzk[zzj]:=zzk[zzj+1]
zzk[zzj+1]:=zzt
zzt:=zzl[zzj]
zzl[zzj]:=zzl[zzj+1]
zzl[zzj+1]:=zzt
EndIf
EndFor
EndFor
EndIf
zzs:=string(zzl)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzl:=approx(zzl)
EndIf
Return zzl
EndFunc
