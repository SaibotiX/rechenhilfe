## name: mischung
## gruppe: 25
## syntax: mischung(c1,V1,c2,V2)
## kurz: Mischt zwei Lösungen: Gesamtmenge und Konzentration der Mischung
## param: c1 | Konzentration der Lösung 1 | 40
## param: V1 | Menge der Lösung 1 | 2
## param: c2 | Konzentration der Lösung 2 (gleiche Einheit wie c1) | 10
## param: V2 | Menge der Lösung 2 (gleiche Einheit wie V1) | 3
## beispiel: mischung(40,2,10,3)
## hinweis: Konzentration = (c1·V1 + c2·V2) / (V1 + V2). Mengen entweder beide als Volumen oder beide als Masse
Define LibPub mischung(zzc1,zzv1,zzc2,zzv2)=Func
©mischung(c1,V1,c2,V2): Mischung zweier Lösungen: Menge und Konzentration
Local zzs,zzc
If zzv1<0 or zzv2<0 Then
Return "Fehler: die Mengen V1 und V2 dürfen nicht negativ sein"
EndIf
zzs:=zzv1+zzv2
If zzs=0 Then
Return "Fehler: die Gesamtmenge V1 + V2 darf nicht 0 sein"
EndIf
zzc:=(zzc1*zzv1+zzc2*zzv2)/zzs
If getType(zzc)="NUM" Then
If fPart(zzc)/=0 Then
zzc:=approx(zzc)
EndIf
EndIf
Return ["Gesamtmenge",zzs;"Konzentration",zzc]
EndFunc
