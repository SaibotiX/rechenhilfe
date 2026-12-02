## name: arireihe
## gruppe: 13
## syntax: arireihe(a1,d,n,sn)
## kurz: Arithmetische Reihe sn=n/2·(2·a1+(n-1)·d) – gesuchte Größe als x
## param: a1 | erstes Glied a1 | 1
## param: d | Differenz d = a(n+1) - a(n) | 1
## param: n | Anzahl n der Glieder (natürliche Zahl ab 1) | 100
## param: sn | Summe sn der ersten n Glieder | x
## beispiel: arireihe(1,1,100,x)
## hinweis: Ist n gesucht, wird die quadratische Gleichung gelöst; nur natürliche n zählen (2 Lösungen möglich). an = letztes Glied
Define LibPub arireihe(zza1,zzd,zzn,zzsn)=Func
©arireihe(a1,d,n,sn): sn=n/2·(2·a1+(n-1)·d) – gesuchte Größe als x
Local zzu,zza,zzb,zzc,zzs,zzt,zzw,zzm,zzdi,zzr1,zzr2,zzq,zzl,zzk,zzi,zzc1,zzc2
zzu:=0
If string(zza1)="x" Then
zzu:=zzu+1
EndIf
If string(zzd)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzsn)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzn)/="x" Then
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt<1 or fPart(zzt)/=0 Then
Return "Fehler: n muss eine natürliche Zahl ≥ 1 sein (Anzahl der Glieder)"
EndIf
EndIf
EndIf
zza:=zza1
zzb:=zzd
zzc:=zzn
zzs:=zzsn
If string(zzsn)="x" Then
zzs:=zzn/2*(2*zza1+(zzn-1)*zzd)
ElseIf string(zza1)="x" Then
zza:=zzsn/zzn-(zzn-1)*zzd/2
ElseIf string(zzd)="x" Then
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt=1 Then
Return "Fehler: für n = 1 ist d nicht bestimmbar (es gilt immer s1 = a1)"
EndIf
EndIf
zzb:=2*(zzsn-zzn*zza1)/(zzn*(zzn-1))
Else
zzt:=approx(zza1)
zzw:=approx(zzd)
zzm:=approx(zzsn)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" or getType(zzm)/="NUM" Then
Return "Fehler: wenn n = x ist, müssen a1, d und sn Zahlen sein"
EndIf
If zzw=0 Then
If zzt=0 Then
Return "Fehler: a1 = 0 und d = 0: alle Glieder sind 0, n ist nicht bestimmbar"
EndIf
zzr1:=zzsn/zza1
zzr2:=zzr1
Else
zzdi:=(2*zza1-zzd)^2+8*zzd*zzsn
If approx(zzdi)<0 Then
Return "Fehler: keine Lösung für n (die quadratische Gleichung hat keine reelle Lösung)"
EndIf
zzr1:=(zzd-2*zza1-sqrt(zzdi))/(2*zzd)
zzr2:=(zzd-2*zza1+sqrt(zzdi))/(2*zzd)
If approx(zzr1)>approx(zzr2) Then
zzq:=zzr1
zzr1:=zzr2
zzr2:=zzq
EndIf
EndIf
zzq:={zzr1,zzr2}
zzl:={0,0}
zzk:=0
For zzi,1,2
zzt:=approx(zzq[zzi])
zzw:=round(zzt,0)
If abs(zzt-zzw)<=10^(0-9)*abs(zzw) and zzw>=1 Then
If zzk=0 Then
zzk:=1
zzl[1]:=exact(zzw)
ElseIf exact(zzw)/=zzl[1] Then
zzk:=2
zzl[2]:=exact(zzw)
EndIf
EndIf
EndFor
If zzk=0 Then
If approx(zzr1)=approx(zzr2) Then
Return "Fehler: kein natürliches n gefunden (die Gleichung liefert n = "&string(approx(zzr1))&")"
EndIf
Return "Fehler: kein natürliches n gefunden (die Gleichung liefert n = "&string(approx(zzr1))&" und n = "&string(approx(zzr2))&")"
EndIf
If zzk=2 Then
zzc1:=zzl[1]
zzc2:=zzl[2]
Return ["Lösung",1,2;"a1",zza1,zza1;"d",zzd,zzd;"n",zzc1,zzc2;"sn",zzsn,zzsn;"an",zza1+(zzc1-1)*zzd,zza1+(zzc2-1)*zzd]
EndIf
zzc:=zzl[1]
EndIf
Return ["a1",zza;"d",zzb;"n",zzc;"sn",zzs;"an",zza+(zzc-1)*zzb]
EndFunc
