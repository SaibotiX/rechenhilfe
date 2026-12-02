## name: mittlaenderung
## gruppe: 14
## syntax: mittlaenderung(xl,yl)
## kurz: Mittlere Änderung Δy/Δx zwischen aufeinanderfolgenden Messpunkten
## param: xl | Liste der x-Werte (z. B. Zeiten) | {0,1,2,4,8,16}
## param: yl | Liste der y-Werte (gleich viele) | {10,10.3,10.62,11.27,12.71,16.16}
## beispiel: mittlaenderung({0,1,2,4,8,16},{10,10.3,10.62,11.27,12.71,16.16})
## hinweis: Ergebnis k gehört zum Intervall vom k-ten zum (k+1)-ten Punkt; Einheit = Einheit y pro Einheit x
Define LibPub mittlaenderung(zzxl,zzyl)=Func
©mittlaenderung(xl,yl): Liste der Differenzenquotienten Δy/Δx
Local zzn,zzl,zzi,zzdx,zzt
If getType(zzxl)="NUM" or getType(zzyl)="NUM" Then
Return "Fehler: xl und yl müssen Listen sein, z. B. {0,1,2} und {10,10.3,10.62}"
EndIf
zzn:=dim(zzxl)
zzt:=dim(zzyl)
If getType(zzn)/="NUM" or getType(zzt)/="NUM" Then
Return "Fehler: xl und yl müssen Listen sein, z. B. {0,1,2} und {10,10.3,10.62}"
EndIf
If zzn/=zzt Then
Return "Fehler: xl und yl müssen gleich viele Werte haben"
EndIf
If zzn<2 Then
Return "Fehler: mindestens 2 Messpunkte angeben"
EndIf
zzl:=newList(zzn-1)
For zzi,1,zzn-1
zzdx:=zzxl[zzi+1]-zzxl[zzi]
zzt:=approx(zzdx)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: zwei aufeinanderfolgende x-Werte sind gleich (Division durch 0)"
EndIf
EndIf
zzl[zzi]:=(zzyl[zzi+1]-zzyl[zzi])/zzdx
EndFor
Return zzl
EndFunc
