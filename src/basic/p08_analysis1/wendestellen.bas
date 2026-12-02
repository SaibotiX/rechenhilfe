## name: wendestellen
## gruppe: 16
## syntax: wendestellen(f,x)
## kurz: Wendestellen (f'' = 0 mit Vorzeichenwechsel): Zeilen x, y
## param: f | Funktionsterm, z. B. x^3-6*x^2+9*x+2 | x^3-6*x^2+9*x+2
## param: x | Variable | x
## beispiel: wendestellen(x^3-6*x^2+9*x+2,x)
## spalten: x | y = f(x)
## hinweis: Geprüft wird f''(x) = 0 und f'''(x) ungleich 0 (sonst die nächste nicht verschwindende Ableitung). Bogenmaß.
Define LibPub wendestellen(zzf,zzv)=Func
©wendestellen(f,x): Wendestellen: Zeilen x, y (f''=0, f'''≠0)
Local zzmo,zzq,zzf2,zzs,zzl,zzk,zzn,zzi,zzj,zzt,zzok,zzm,zzc,zzx,zzy,zzart,zzdk,zzo,zzw,zzu,zzul,zzcl
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf2:=derivative(zzf,zzv,2)
zzq:=approx(zzf2)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return "Keine Wendestellen: f'' = 0 überall (f ist linear oder konstant)"
EndIf
Return "Keine Wendestellen: f'' = "&string(zzf2)&" ist konstant (f ist quadratisch)"
EndIf
zzl:=zeros(zzf2,zzv)
zzn:=dim(zzl)
If zzn=0 Then
Return "Keine Wendestellen: f'' hat keine Nullstelle"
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
Return "Stellen mit f'' = 0: "&string(zzl)&" – nicht prüfbar (Parameter oder unendlich viele Stellen)"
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
zzc:=0
zzm:=0
zzu:=0
zzul:=0
zzcl:=0
For zzi,1,zzn
zzx:=zzl[zzi]
zzart:=2
zzdk:=zzf2
zzo:=3
While zzo<=12 and zzart=2
zzdk:=derivative(zzdk,zzv)
zzw:=approx(limit(zzdk,zzv,zzx))
If getType(zzw)/="NUM" Then
zzo:=13
ElseIf abs(zzw)>10^(0-10) Then
zzart:=mod(zzo,2)
EndIf
zzo:=zzo+1
EndWhile
If zzart=1 Then
zzy:=limit(zzf,zzv,zzx)
zzs:=string(zzx)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzx:=approx(zzx)
EndIf
zzs:=string(zzy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy:=approx(zzy)
EndIf
zzc:=zzc+1
If zzc=1 Then
zzm:=[zzx,zzy]
zzcl:={zzx}
Else
zzm:=colAugment(zzm,[zzx,zzy])
zzcl:=augment(zzcl,{zzx})
EndIf
ElseIf zzart=2 Then
zzu:=zzu+1
If zzu=1 Then
zzul:={zzx}
Else
zzul:=augment(zzul,{zzx})
EndIf
EndIf
EndFor
If zzu>0 Then
zzs:=string(zzul)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzul:=approx(zzul)
EndIf
If zzc=0 Then
Return "Keine sichere Wendestelle: f'' = 0 bei x = "&string(zzul)&", aber Vorzeichenwechsel nicht entscheidbar (höhere Ableitungen dort nicht definiert)"
EndIf
Return "Wendestellen bei x = "&string(zzcl)&"; nicht entscheidbar bei x = "&string(zzul)&" – Details: f'' links und rechts davon prüfen"
EndIf
If zzc=0 Then
zzs:=string(zzl)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzl:=approx(zzl)
EndIf
Return "Keine Wendestellen: f'' = 0 bei "&string(zzl)&", aber ohne Vorzeichenwechsel"
EndIf
Return zzm
EndFunc
