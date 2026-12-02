## name: geofolge2
## gruppe: 13
## syntax: geofolge2(n1,bn1,n2,bn2)
## kurz: Geometrische Folge aus zwei bekannten Gliedern: b1, q, Gesetz
## param: n1 | Nummer des 1. bekannten Glieds | 2
## param: bn1 | Wert dieses Glieds (b mit Index n1) | 6
## param: n2 | Nummer des 2. bekannten Glieds | 5
## param: bn2 | Wert dieses Glieds (b mit Index n2) | 48
## beispiel: geofolge2(2,6,5,48)
## hinweis: q = (bn2/bn1)^(1/(n2-n1)). Ist n2-n1 gerade, passt auch -q: dann 2 Lösungen (Lösung 1 mit q > 0)
Define LibPub geofolge2(zzn1,zzb1,zzn2,zzb2)=Func
©geofolge2(n1,bn1,n2,bn2): geom. Folge aus 2 Gliedern: b1, q, Gesetz
Local zzt,zzw,zzh,zzk1,zzk2,zzv1,zzv2,zzk,zzr,zzq,zzb,zzq2,zzbb,zzs1,zzs2
zzt:=approx({zzn1,zzb1,zzn2,zzb2})
For zzw,1,4
zzh:=zzt[zzw]
If getType(zzh)/="NUM" Then
Return "Fehler: alle vier Angaben müssen Zahlen sein"
EndIf
EndFor
If zzt[1]<1 or fPart(zzt[1])/=0 or zzt[3]<1 or fPart(zzt[3])/=0 Then
Return "Fehler: n1 und n2 müssen natürliche Zahlen ≥ 1 sein (Nummern der Glieder)"
EndIf
If zzt[1]=zzt[3] Then
Return "Fehler: n1 und n2 müssen verschieden sein"
EndIf
If zzt[2]=0 or zzt[4]=0 Then
Return "Fehler: die Glieder einer geometrischen Folge sind ungleich 0"
EndIf
If zzt[1]<zzt[3] Then
zzk1:=zzn1
zzv1:=zzb1
zzk2:=zzn2
zzv2:=zzb2
Else
zzk1:=zzn2
zzv1:=zzb2
zzk2:=zzn1
zzv2:=zzb1
EndIf
zzk:=zzk2-zzk1
zzr:=zzv2/zzv1
If mod(zzk,2)=0 and approx(zzr)<0 Then
Return "Fehler: kein reelles q (die Glieder haben verschiedene Vorzeichen, n2-n1 ist gerade)"
EndIf
If approx(zzr)<0 Then
zzq:=0-(0-zzr)^(1/zzk)
Else
zzq:=zzr^(1/zzk)
EndIf
zzb:=zzv1/zzq^(zzk1-1)
If getType(zzb)="NUM" Then
zzs1:=string(zzb)
Else
zzs1:="("&string(zzb)&")"
EndIf
zzt:=approx(zzq)
If getType(zzq)="NUM" and zzt>0 and fPart(zzt)=0 Then
zzs1:=(zzs1)&"·"&string(zzq)&"^(n-1)"
Else
zzs1:=(zzs1)&"·("&string(zzq)&")^(n-1)"
EndIf
If mod(zzk,2)=0 Then
zzq2:=0-zzq
zzbb:=zzv1/zzq2^(zzk1-1)
If getType(zzbb)="NUM" Then
zzs2:=string(zzbb)
Else
zzs2:="("&string(zzbb)&")"
EndIf
zzs2:=(zzs2)&"·("&string(zzq2)&")^(n-1)"
Return ["Lösung",1,2;"b1",zzb,zzbb;"q",zzq,zzq2;"Gesetz bn =",zzs1,zzs2]
EndIf
Return ["b1",zzb;"q",zzq;"Gesetz bn =",zzs1]
EndFunc
