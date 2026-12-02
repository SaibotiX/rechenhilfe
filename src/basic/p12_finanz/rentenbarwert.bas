## name: rentenbarwert
## gruppe: 21
## syntax: rentenbarwert(R,i,n,B,vs)
## kurz: Barwert B einer Rente (vs: 0 nachschüssig, 1 vorschüssig), gesucht=x
## param: R | Ratenhöhe (größer als 0) | 2900
## param: i | Zinssatz pro Rentenperiode (0.055 = 5.5 %) | 0.055
## param: n | Anzahl der Raten | 9
## param: B | Barwert (größer als 0) | x
## param: vs | 0 = nachschüssig (Zahlung am Periodenende), 1 = vorschüssig (am Anfang) | 1
## beispiel: rentenbarwert(2900,0.055,9,x,1)
## hinweis: Kredit = Barwert einer nachschüssigen Rente: Rate R mit B = Kreditbetrag und R = x
Define LibPub rentenbarwert(zzr,zzi,zzn,zzb,zzvs)=Func
©rentenbarwert(R,i,n,B,vs): Barwert einer Rente – gesuchte Größe = x
Local zzmo,zzu,zzneg,zzart,zzq,zza,zzw,zzc,zzd,zzs,zzm,zzrho,zzdd,zzc2,zzc3,zzc4,zzc5,zzj,zzlo,zzhi
zzmo:=setMode(5,2)
If string(zzvs)="x" Then
Return "Fehler: vs muss 0 (nachschüssig) oder 1 (vorschüssig) sein"
EndIf
If zzvs/=0 and zzvs/=1 Then
Return "Fehler: vs muss 0 (nachschüssig) oder 1 (vorschüssig) sein"
EndIf
zzu:=0
zzneg:=0
If string(zzr)="x" Then
zzu:=zzu+1
Else
If zzr<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzi)="x" Then
zzu:=zzu+1
Else
If zzi<=0-1 Then
zzneg:=2
EndIf
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
Else
If zzn<=0 Then
zzneg:=3
EndIf
EndIf
If string(zzb)="x" Then
zzu:=zzu+1
Else
If zzb<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine der Größen R, i, n, B muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: R und B müssen größer als 0 sein"
EndIf
If zzneg=2 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 3 % = 0.03)"
EndIf
If zzneg=3 Then
Return "Fehler: die Anzahl der Raten n muss größer als 0 sein"
EndIf
If zzvs=1 Then
zzart:="vorschüssig"
Else
zzart:="nachschüssig"
EndIf
zza:=zzr
zzw:=zzi
zzc:=zzn
zzd:=zzb
If string(zzb)="x" Then
If zzi=0 Then
zzd:=zzn*zzr
Else
zzq:=1+zzi
zzd:=zzr*(1-zzq^(0-zzn))/(zzq-1)*zzq^zzvs
EndIf
ElseIf string(zzr)="x" Then
If zzi=0 Then
zza:=zzb/zzn
Else
zzq:=1+zzi
zza:=zzb*(zzq-1)/((1-zzq^(0-zzn))*zzq^zzvs)
EndIf
ElseIf string(zzn)="x" Then
If zzi=0 Then
zzc:=zzb/zzr
Else
zzq:=1+zzi
zzs:=1-zzb*(zzq-1)/(zzr*zzq^zzvs)
If zzs<=0 Then
Return "Fehler: die Rate R ist nicht größer als die Zinsen – B wird nie aufgebraucht (n unendlich)"
EndIf
zzc:=(0-ln(zzs))/ln(zzq)
EndIf
Return ["R",zza;"i",zzw;"n",zzc;"B",zzd;"Rentenart",zzart;"n aufgerundet",ceiling(round(zzc,6))]
Else
If fPart(zzn)/=0 Then
Return "Fehler: ist i gesucht, muss n eine ganze Zahl sein"
EndIf
zzm:=zzn-zzvs
zzrho:=zzb/zzr-zzvs
If zzm=0 Then
Return "Fehler: bei n=1 vorschüssig ist B=R für jeden Zinssatz – i ist nicht bestimmt"
EndIf
If zzrho<=0 Then
Return "Fehler: kein Zinssatz möglich (bei vorschüssig muss B größer als R sein)"
EndIf
zzdd:=zzrho-zzm
If zzm=1 Then
zzw:=(1-zzrho)/zzrho
ElseIf abs(zzdd)<=zzm*10^(0-3) Then
zzc2:=zzm*(zzm+1)/2
zzc3:=zzc2*(zzm+2)/3
zzc4:=zzc3*(zzm+3)/4
zzc5:=zzc4*(zzm+4)/5
zzw:=(0-2*zzdd)/(zzc2+sqrt(zzc2^2+4*zzc3*zzdd))
For zzj,1,2
zzw:=zzw-(zzw*(zzc3*zzw-zzc2+zzw^2*(zzc5*zzw-zzc4))-zzdd)/(2*zzc3*zzw-zzc2+zzw^2*(4*zzc5*zzw-3*zzc4))
EndFor
Else
If zzdd<0 Then
zzhi:=zzm/zzrho
Else
zzhi:=(zzm/zzrho)^(1/zzm)
EndIf
zzlo:=(zzm/zzrho)^(2/(zzm+1))
zzs:=nSolve((1-yy1^(0-zzm))/(yy1-1)=zzrho,yy1=(zzlo+zzhi)/2,zzlo,zzhi)
If getType(zzs)/="NUM" Then
Return "Fehler: i konnte nicht numerisch bestimmt werden"
EndIf
zzq:=zzs
If abs((1-zzq^(0-zzm))/(zzq-1)-zzrho)>zzrho*10^(0-6) Then
Return "Fehler: i konnte nicht numerisch bestimmt werden"
EndIf
zzw:=zzq-1
EndIf
EndIf
Return ["R",zza;"i",zzw;"n",zzc;"B",zzd;"Rentenart",zzart]
EndFunc
