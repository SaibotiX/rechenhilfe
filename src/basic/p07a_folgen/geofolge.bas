## name: geofolge
## gruppe: 13
## syntax: geofolge(b1,q,n,bn)
## kurz: Geometrische Folge bn=b1·q^(n-1) – gesuchte Größe als x eingeben
## param: b1 | erstes Glied b1 (nicht 0) | 1
## param: q | Quotient q = b(n+1)/b(n) (nicht 0) | 2
## param: n | Nummer n des Glieds (natürliche Zahl ab 1) | 64
## param: bn | n-tes Glied bn | x
## beispiel: geofolge(1,2,64,x)
## hinweis: Zählung ab n = 1 (b1 = erstes Glied); beginnt die Zählung bei 0 (W0, K0), ist n um 1 größer. sn = Summe der ersten n Glieder
Define LibPub geofolge(zzb1,zzq,zzn,zzbn)=Func
©geofolge(b1,q,n,bn): bn=b1·q^(n-1) – gesuchte Größe als x eingeben
Local zzu,zza,zzb,zzc,zze,zzs,zzt,zzw,zzm,zzr,zzk,zzq2,zzs2
zzu:=0
If string(zzb1)="x" Then
zzu:=zzu+1
EndIf
If string(zzq)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzbn)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If string(zzn)/="x" Then
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt<1 or fPart(zzt)/=0 Then
Return "Fehler: n muss eine natürliche Zahl ≥ 1 sein (Nummer des Glieds)"
EndIf
EndIf
EndIf
If string(zzb1)/="x" Then
zzt:=approx(zzb1)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: b1 darf nicht 0 sein (sonst keine geometrische Folge)"
EndIf
EndIf
EndIf
If string(zzq)/="x" Then
zzt:=approx(zzq)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: q darf nicht 0 sein (sonst keine geometrische Folge)"
EndIf
EndIf
EndIf
If string(zzbn)/="x" Then
zzt:=approx(zzbn)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: bn darf nicht 0 sein (alle Glieder einer geometrischen Folge sind ungleich 0)"
EndIf
EndIf
EndIf
zza:=zzb1
zzb:=zzq
zzc:=zzn
zze:=zzbn
If string(zzbn)="x" Then
zze:=zzb1*zzq^(zzn-1)
ElseIf string(zzb1)="x" Then
zza:=zzbn/zzq^(zzn-1)
ElseIf string(zzq)="x" Then
zzt:=approx(zzb1)
zzw:=approx(zzn)
zzm:=approx(zzbn)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" or getType(zzm)/="NUM" Then
Return "Fehler: wenn q = x ist, müssen b1, n und bn Zahlen sein"
EndIf
If zzw=1 Then
Return "Fehler: für n = 1 ist q nicht bestimmbar (es gilt immer b1 = bn)"
EndIf
zzr:=zzbn/zzb1
zzk:=zzn-1
If mod(zzk,2)=0 Then
If approx(zzr)<0 Then
Return "Fehler: kein reelles q (bn/b1 < 0, aber n-1 ist gerade)"
EndIf
zzb:=zzr^(1/zzk)
zzq2:=0-zzb
If approx(zzb)=1 Then
zzs:=zzn*zzb1
Else
zzs:=zzb1*(zzb^zzn-1)/(zzb-1)
EndIf
zzs2:=zzb1*(zzq2^zzn-1)/(zzq2-1)
Return ["Lösung",1,2;"b1",zzb1,zzb1;"q",zzb,zzq2;"n",zzn,zzn;"bn",zzbn,zzbn;"sn",zzs,zzs2]
EndIf
If approx(zzr)<0 Then
zzb:=0-(0-zzr)^(1/zzk)
Else
zzb:=zzr^(1/zzk)
EndIf
Else
zzt:=approx(zzb1)
zzw:=approx(zzq)
zzm:=approx(zzbn)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" or getType(zzm)/="NUM" Then
Return "Fehler: wenn n = x ist, müssen b1, q und bn Zahlen sein"
EndIf
If abs(zzw)=1 Then
Return "Fehler: für q = 1 oder q = -1 ist n nicht eindeutig bestimmbar"
EndIf
zzr:=zzbn/zzb1
If zzw>0 and approx(zzr)<0 Then
Return "Fehler: bn ist kein Glied dieser Folge (bn/b1 < 0, aber q > 0)"
EndIf
zzc:=ln(abs(zzr))/ln(abs(zzq))+1
zzt:=approx(zzc)
zzw:=round(zzt,0)
If abs(zzt-zzw)>10^(0-9)*abs(zzw) or zzw<1 Then
Return "Fehler: bn ist kein Glied dieser Folge (n = "&string(zzt)&" ist keine natürliche Zahl ≥ 1)"
EndIf
zzc:=exact(zzw)
zzt:=approx(zzb1*zzq^(zzc-1))
If abs(zzt-zzm)>10^(0-9)*abs(zzm) Then
Return "Fehler: bn ist kein Glied dieser Folge (das Vorzeichen passt nicht)"
EndIf
EndIf
zzt:=approx(zzb)
If getType(zzt)="NUM" Then
If zzt=1 Then
zzs:=zzc*zza
Else
zzs:=zza*(zzb^zzc-1)/(zzb-1)
EndIf
Else
zzs:=zza*(zzb^zzc-1)/(zzb-1)
EndIf
Return ["b1",zza;"q",zzb;"n",zzc;"bn",zze;"sn",zzs]
EndFunc
