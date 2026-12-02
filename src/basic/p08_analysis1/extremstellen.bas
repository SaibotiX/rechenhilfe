## name: extremstellen
## gruppe: 16
## syntax: extremstellen(f,x)
## kurz: Stellen mit waagrechter Tangente (f' = 0): x, y und Art des Punkts
## param: f | Funktionsterm, z. B. x^3-3*x | x^3-3*x
## param: x | Variable | x
## beispiel: extremstellen(x^3-3*x,x)
## spalten: x | y = f(x) | Art
## hinweis: Art: 1 = Hochpunkt, -1 = Tiefpunkt, 0 = Sattel-/Terrassenpunkt (2 = nicht entscheidbar). Bogenmaß.
Define LibPub extremstellen(zzf,zzv)=Func
©extremstellen(f,x): f'=0: Zeilen x, y, Art (1 Hoch, -1 Tief, 0 Sattel)
Local zzmo,zzq,zzf1,zzs,zzl,zzk,zzn,zzi,zzj,zzt,zzok,zzm,zzx,zzy,zzart,zzdk,zzo,zzw
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf1:=derivative(zzf,zzv)
zzq:=approx(zzf1)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return "Keine Extremstellen: f ist konstant (f' = 0 überall)"
EndIf
Return "Keine Extremstellen: f' = "&string(zzf1)&" ist konstant (f ist linear)"
EndIf
zzl:=zeros(zzf1,zzv)
zzn:=dim(zzl)
If zzn=0 Then
Return "Keine Extremstellen: f' hat keine Nullstelle (nirgends waagrechte Tangente)"
EndIf
zzk:=approx(zzl)
zzok:=1
For zzi,1,zzn
zzt:=zzk[zzi]
If getType(zzt)/="NUM" Then
zzok:=0
EndIf
EndFor
If zzok=0 Then
Return "Stellen mit f' = 0: "&string(zzl)&" – Art nicht bestimmbar (Parameter oder unendlich viele Stellen)"
EndIf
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
zzm:=0
For zzi,1,zzn
zzx:=zzl[zzi]
zzy:=limit(zzf,zzv,zzx)
zzart:=2
zzdk:=zzf1
zzo:=2
While zzo<=12 and zzart=2
zzdk:=derivative(zzdk,zzv)
zzw:=approx(limit(zzdk,zzv,zzx))
If getType(zzw)/="NUM" Then
zzo:=13
ElseIf abs(zzw)>10^(0-10) Then
If mod(zzo,2)=1 Then
zzart:=0
ElseIf zzw>0 Then
zzart:=0-1
Else
zzart:=1
EndIf
EndIf
zzo:=zzo+1
EndWhile
zzs:=string(zzx)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzx:=approx(zzx)
EndIf
zzs:=string(zzy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy:=approx(zzy)
EndIf
If zzi=1 Then
zzm:=[zzx,zzy,zzart]
Else
zzm:=colAugment(zzm,[zzx,zzy,zzart])
EndIf
EndFor
Return zzm
EndFunc
