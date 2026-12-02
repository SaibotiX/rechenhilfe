## name: arifolge2
## gruppe: 13
## syntax: arifolge2(n1,an1,n2,an2)
## kurz: Arithmetische Folge aus zwei bekannten Gliedern: a1, d, Gesetz
## param: n1 | Nummer des 1. bekannten Glieds | 3
## param: an1 | Wert dieses Glieds (a mit Index n1) | 11
## param: n2 | Nummer des 2. bekannten Glieds | 8
## param: an2 | Wert dieses Glieds (a mit Index n2) | 31
## beispiel: arifolge2(3,11,8,31)
## hinweis: d = (an2-an1)/(n2-n1), a1 = an1-(n1-1)·d. Das Gesetz wird als Text angezeigt (n = Nummer des Glieds)
Define LibPub arifolge2(zzn1,zza1,zzn2,zza2)=Func
©arifolge2(n1,an1,n2,an2): arithm. Folge aus 2 Gliedern: a1, d, Gesetz
Local zzt,zzw,zzd,zza,zzc,zzh,zzs1,zzs2
zzt:=approx({zzn1,zza1,zzn2,zza2})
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
zzd:=(zza2-zza1)/(zzn2-zzn1)
zza:=zza1-(zzn1-1)*zzd
zzc:=zza-zzd
zzs1:=string(zza)
If approx(zzd)<0 Then
zzh:=0-zzd
zzs1:=(zzs1)&"-(n-1)·"
Else
zzh:=zzd
zzs1:=(zzs1)&"+(n-1)·"
EndIf
If getType(zzh)="NUM" Then
zzs1:=(zzs1)&string(zzh)
Else
zzs1:=(zzs1)&"("&string(zzh)&")"
EndIf
zzt:=approx(zzd)
If zzt=0 Then
zzs2:=string(zza)
Else
If zzt=1 Then
zzs2:="n"
ElseIf zzt=0-1 Then
zzs2:="-n"
ElseIf getType(zzd)="NUM" Then
zzs2:=string(zzd)&"·n"
Else
zzs2:="("&string(zzd)&")·n"
EndIf
zzw:=approx(zzc)
If zzw<0 Then
zzh:=0-zzc
zzs2:=(zzs2)&"-"
ElseIf zzw>0 Then
zzh:=zzc
zzs2:=(zzs2)&"+"
EndIf
If zzw/=0 Then
If getType(zzh)="NUM" Then
zzs2:=(zzs2)&string(zzh)
Else
zzs2:=(zzs2)&"("&string(zzh)&")"
EndIf
EndIf
EndIf
Return ["a1",zza;"d",zzd;"Gesetz an =",zzs1;"vereinfacht an =",zzs2]
EndFunc
