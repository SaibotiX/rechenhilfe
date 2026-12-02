## name: mischkreuz
## gruppe: 25
## syntax: mischkreuz(c1,c2,cz)
## kurz: Mischungskreuz: Teile von Lösung 1 und 2 für die Zielkonzentration
## param: c1 | Konzentration der Lösung 1 | 40
## param: c2 | Konzentration der Lösung 2 | 10
## param: cz | gewünschte Konzentration (zwischen c1 und c2) | 22
## beispiel: mischkreuz(40,10,22)
## hinweis: Mischungsverhältnis Lösung 1 : Lösung 2 = (c2 - cz) : (cz - c1), als Beträge. Anteil = Teil der Gesamtmenge
Define LibPub mischkreuz(zzc1,zzc2,zzcz)=Func
©mischkreuz(c1,c2,cz): Mischungskreuz, Teile Lösung 1 : Lösung 2 für cz
Local zzt1,zzt2,zza1,zza2
If zzc1=zzc2 Then
Return "Fehler: c1 und c2 müssen verschieden sein"
EndIf
If zzcz<min(zzc1,zzc2) or zzcz>max(zzc1,zzc2) Then
Return "Fehler: die Zielkonzentration cz muss zwischen c1 und c2 liegen"
EndIf
zzt1:=abs(zzc2-zzcz)
zzt2:=abs(zzcz-zzc1)
zza1:=zzt1/(zzt1+zzt2)
zza2:=zzt2/(zzt1+zzt2)
If getType(zza1)="NUM" Then
If fPart(zza1)/=0 Then
zza1:=approx(zza1)
EndIf
EndIf
If getType(zza2)="NUM" Then
If fPart(zza2)/=0 Then
zza2:=approx(zza2)
EndIf
EndIf
Return ["Teile Lösung 1",zzt1;"Teile Lösung 2",zzt2;"Anteil Lösung 1",zza1;"Anteil Lösung 2",zza2]
EndFunc
