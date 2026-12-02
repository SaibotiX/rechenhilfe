## name: proportion
## gruppe: 25
## syntax: proportion(a,b,c,d)
## kurz: Verhältnisgleichung a : b = c : d, gesuchte Größe als x eingeben
## param: a | erstes Glied (links vorne) | 1
## param: b | zweites Glied (links hinten) | 4
## param: c | drittes Glied (rechts vorne) | 5
## param: d | viertes Glied (rechts hinten) | x
## beispiel: proportion(1,4,5,x)
## hinweis: Auch für Strahlensatz und ähnliche Dreiecke. Die Zeile Quotient a/b zeigt den Wert des Verhältnisses a : b
Define LibPub proportion(zza,zzb,zzc,zzd)=Func
©proportion(a,b,c,d): a : b = c : d; gesuchte Größe = x
Local zzu,zzk,zzl,zzv,zzq
zzu:=0
zzk:=1
If string(zza)="x" Then
zzu:=zzu+1
zzk:=1
EndIf
If string(zzb)="x" Then
zzu:=zzu+1
zzk:=2
EndIf
If string(zzc)="x" Then
zzu:=zzu+1
zzk:=3
EndIf
If string(zzd)="x" Then
zzu:=zzu+1
zzk:=4
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzk=1 Then
If zzb=0 or zzd=0 Then
Return "Fehler: b und d dürfen nicht 0 sein (Division durch 0)"
EndIf
zzv:=zzb*zzc/zzd
ElseIf zzk=2 Then
If zzd=0 Then
Return "Fehler: b und d dürfen nicht 0 sein (Division durch 0)"
EndIf
If zza=0 or zzc=0 Then
Return "Fehler: keine eindeutige Lösung (a und c dürfen hier nicht 0 sein)"
EndIf
zzv:=zza*zzd/zzc
ElseIf zzk=3 Then
If zzb=0 or zzd=0 Then
Return "Fehler: b und d dürfen nicht 0 sein (Division durch 0)"
EndIf
zzv:=zza*zzd/zzb
Else
If zzb=0 Then
Return "Fehler: b und d dürfen nicht 0 sein (Division durch 0)"
EndIf
If zza=0 or zzc=0 Then
Return "Fehler: keine eindeutige Lösung (a und c dürfen hier nicht 0 sein)"
EndIf
zzv:=zzb*zzc/zza
EndIf
If getType(zzv)="NUM" Then
If fPart(zzv)/=0 Then
zzv:=approx(zzv)
EndIf
EndIf
zzl:={zza,zzb,zzc,zzd}
zzl[zzk]:=zzv
zzq:=zzl[1]/zzl[2]
If getType(zzq)="NUM" Then
If fPart(zzq)/=0 Then
zzq:=approx(zzq)
EndIf
EndIf
Return ["a",zzl[1];"b",zzl[2];"c",zzl[3];"d",zzl[4];"Quotient a/b",zzq]
EndFunc
