## name: verduennung
## gruppe: 25
## syntax: verduennung(c0,V0,V1)
## kurz: Verdünnung: Faktor F = V1/V0 und Konzentration nachher c0/F
## param: c0 | Konzentration vor der Verdünnung | 2
## param: V0 | entnommenes Volumen (vor der Verdünnung) | 0.025
## param: V1 | Volumen nach dem Auffüllen (gleiche Einheit wie V0) | 10
## beispiel: verduennung(2,0.025,10)
## hinweis: V0 und V1 in derselben Einheit (25 μL = 0.025 mL). Verhältnis 1 : F. Lösungsmittel = zugegebene Menge V1 - V0
Define LibPub verduennung(zzc0,zzv0,zzv1)=Func
©verduennung(c0,V0,V1): Verdünnungsfaktor F = V1/V0, Konzentration c0/F
Local zzf,zzc
If zzv0<=0 Then
Return "Fehler: das Volumen V0 muss größer als 0 sein"
EndIf
If zzv1<zzv0 Then
Return "Fehler: V1 darf nicht kleiner als V0 sein (Faktor F mindestens 1)"
EndIf
If zzc0<0 Then
Return "Fehler: die Konzentration c0 darf nicht negativ sein"
EndIf
zzf:=zzv1/zzv0
zzc:=zzc0/zzf
If getType(zzf)="NUM" Then
If fPart(zzf)/=0 Then
zzf:=approx(zzf)
EndIf
EndIf
If getType(zzc)="NUM" Then
If fPart(zzc)/=0 Then
zzc:=approx(zzc)
EndIf
EndIf
Return ["Faktor F",zzf;"Konz. nachher",zzc;"Lösungsmittel",zzv1-zzv0]
EndFunc
