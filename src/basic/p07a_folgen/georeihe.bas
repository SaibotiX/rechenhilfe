## name: georeihe
## gruppe: 13
## syntax: georeihe(b1,q,n,sn)
## kurz: Geometrische Reihe sn=b1·(q^n-1)/(q-1) – gesuchte Größe als x
## param: b1 | erstes Glied b1 (nicht 0) | 1
## param: q | Quotient q (nicht 0; q = 1 erlaubt) | 2
## param: n | Anzahl n der Glieder (natürliche Zahl ab 1) | 64
## param: sn | Summe sn der ersten n Glieder | x
## beispiel: georeihe(1,2,64,x)
## hinweis: q = 1: sn = n·b1. q = x wird numerisch gelöst (Dezimalzahlen, eventuell 2 Lösungen). bn = letztes Glied
Define LibPub georeihe(zzb1,zzq,zzn,zzsn)=Func
©georeihe(b1,q,n,sn): sn=b1·(q^n-1)/(q-1) – gesuchte Größe als x
Local zzu,zza,zzb,zzc,zzs,zzt,zzw,zzm,zzr,zzl,zzp,zzv,zzk,zzi,zzj,zzh,zzf,zzq1,zzq2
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
zza:=zzb1
zzb:=zzq
zzc:=zzn
zzs:=zzsn
If string(zzsn)="x" Then
zzt:=approx(zzq)
zzf:=0
If getType(zzt)="NUM" Then
If zzt=1 Then
zzf:=1
EndIf
EndIf
If zzf=1 Then
zzs:=zzn*zzb1
Else
zzs:=zzb1*(zzq^zzn-1)/(zzq-1)
EndIf
ElseIf string(zzb1)="x" Then
zzt:=approx(zzq)
zzf:=0
If getType(zzt)="NUM" Then
If zzt=1 Then
zzf:=1
Else
zzw:=approx(zzq^zzn-1)
If getType(zzw)="NUM" Then
If zzw=0 Then
Return "Fehler: hier ist q^n = 1, die Summe ist für jedes b1 gleich 0 (b1 nicht bestimmbar)"
EndIf
EndIf
EndIf
EndIf
If zzf=1 Then
zza:=zzsn/zzn
Else
zza:=zzsn*(zzq-1)/(zzq^zzn-1)
EndIf
zzt:=approx(zza)
If getType(zzt)="NUM" Then
If zzt=0 Then
Return "Fehler: sn = 0 ergibt b1 = 0 (keine geometrische Folge)"
EndIf
EndIf
ElseIf string(zzn)="x" Then
zzt:=approx(zzb1)
zzw:=approx(zzq)
zzm:=approx(zzsn)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" or getType(zzm)/="NUM" Then
Return "Fehler: wenn n = x ist, müssen b1, q und sn Zahlen sein"
EndIf
If zzw=0-1 Then
Return "Fehler: für q = -1 ist sn abwechselnd b1 und 0, n ist nicht eindeutig bestimmbar"
EndIf
If zzw=1 Then
zzc:=zzsn/zzb1
Else
zzr:=1+zzsn*(zzq-1)/zzb1
zzh:=approx(zzr)
If zzh=0 or (zzw>0 and zzh<0) Then
Return "Fehler: kein n möglich (q^n = 1+sn·(q-1)/b1 hat keine Lösung)"
EndIf
zzc:=ln(abs(zzr))/ln(abs(zzq))
EndIf
zzt:=approx(zzc)
zzh:=round(zzt,0)
If abs(zzt-zzh)>10^(0-9)*abs(zzh) or zzh<1 Then
Return "Fehler: kein natürliches n (die Rechnung liefert n = "&string(zzt)&")"
EndIf
zzc:=exact(zzh)
If zzw=1 Then
zzt:=approx(zzc*zzb1)
Else
zzt:=approx(zzb1*(zzq^zzc-1)/(zzq-1))
EndIf
If abs(zzt-zzm)>10^(0-9)*abs(zzm) Then
Return "Fehler: kein natürliches n (das Vorzeichen von q^n passt nicht)"
EndIf
Else
zzt:=approx(zzb1)
zzw:=approx(zzn)
zzm:=approx(zzsn)
If getType(zzt)/="NUM" or getType(zzw)/="NUM" or getType(zzm)/="NUM" Then
Return "Fehler: wenn q = x ist, müssen b1, n und sn Zahlen sein"
EndIf
If zzw=1 Then
Return "Fehler: für n = 1 ist q nicht bestimmbar (es gilt immer s1 = b1)"
EndIf
If zzw>1000 Then
Return "Fehler: für q = x ist n höchstens 1000 (numerische Lösung)"
EndIf
zzr:=zzm/zzt
zzw:=exact(zzw)
zzl:=newList(zzw)
For zzi,1,zzw
zzl[zzi]:=1
EndFor
zzl[zzw]:=1-zzr
zzp:=polyRoots(approx(zzl))
zzv:={0}
zzk:=0
For zzi,1,dim(zzp)
zzh:=zzp[zzi]
If abs(zzh)>10^(0-12) Then
zzf:=1
For zzj,1,zzk
If abs(zzh-zzv[zzj])<=10^(0-6)*max(1,abs(zzh)) Then
zzf:=0
EndIf
EndFor
If zzf=1 Then
If zzk=0 Then
zzv:={zzh}
Else
zzv:=augment(zzv,{zzh})
EndIf
zzk:=zzk+1
EndIf
EndIf
EndFor
If zzk=0 Then
Return "Fehler: es gibt kein reelles q ≠ 0 mit dieser Summe"
EndIf
If zzk>2 Then
Return "Fehler: numerisch unklar (mehr als 2 Lösungen für q gefunden)"
EndIf
If zzk=2 Then
zzq1:=max(zzv[1],zzv[2])
zzq2:=min(zzv[1],zzv[2])
Return ["Lösung",1,2;"b1",zzb1,zzb1;"q",zzq1,zzq2;"n",zzn,zzn;"sn",zzsn,zzsn;"bn",zzb1*zzq1^(zzn-1),zzb1*zzq2^(zzn-1)]
EndIf
zzb:=zzv[1]
EndIf
Return ["b1",zza;"q",zzb;"n",zzc;"sn",zzs;"bn",zza*zzb^(zzc-1)]
EndFunc
