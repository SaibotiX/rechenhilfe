## name: wertetabelle
## gruppe: 27
## syntax: wertetabelle(f,x,a,b,s)
## kurz: Wertetabelle x | f(x) von a bis b mit Schrittweite s
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable | x
## param: a | Startwert | -3
## param: b | Endwert | 4
## param: s | Schrittweite (nicht 0) | 1
## beispiel: wertetabelle(x^2-x-1,x,-3,4,1)
## spalten: x | f(x)
## hinweis: Höchstens 501 Zeilen. undef = f an dieser Stelle nicht definiert. Bogenmaß.
Define LibPub wertetabelle(zzf,zzv,zza,zzb,zzs)=Func
©wertetabelle(f,x,a,b,s): Wertetabelle x | f(x) von a bis b, Schritt s
Local zzmo,zzq,zzp,zzr,zzn,zzxl,zzyl,zzm,zzi,zzt
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zza)
zzp:=approx(zzb)
zzr:=approx(zzs)
If getType(zzq)/="NUM" or getType(zzp)/="NUM" or getType(zzr)/="NUM" Then
Return "Fehler: a, b und s müssen Zahlen sein"
EndIf
If zzr=0 Then
Return "Fehler: die Schrittweite s darf nicht 0 sein"
EndIf
zzn:=(zzp-zzq)/zzr
If zzn<0 Then
Return "Fehler: mit dieser Schrittweite kommt man von a nicht zu b (Vorzeichen von s prüfen)"
EndIf
If zzn>500 Then
Return "Fehler: zu viele Zeilen (höchstens 501) – größere Schrittweite s wählen"
EndIf
zzxl:=seq(zzv,zzv,zza,zzb,zzs)
zzyl:=seq(zzf,zzv,zza,zzb,zzs)
zzt:=string(zzyl)
If inString(zzt,"sin")>0 or inString(zzt,"cos")>0 or inString(zzt,"tan")>0 or inString(zzt,"cot")>0 or inString(zzt,"sec")>0 or inString(zzt,"csc")>0 Then
zzyl:=approx(zzyl)
EndIf
zzm:=[zzxl[1],zzyl[1]]
For zzi,2,dim(zzxl)
zzm:=colAugment(zzm,[zzxl[zzi],zzyl[zzi]])
EndFor
Return zzm
EndFunc
