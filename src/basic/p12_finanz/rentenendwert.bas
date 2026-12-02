## name: rentenendwert
## gruppe: 21
## syntax: rentenendwert(R,i,n,E,vs)
## kurz: Endwert E einer Rente (vs: 0 nachschüssig, 1 vorschüssig), gesucht=x
## param: R | Ratenhöhe (größer als 0) | 200
## param: i | Zinssatz pro Rentenperiode (0.03 = 3 %) | 0.03
## param: n | Anzahl der Raten | 18
## param: E | Endwert (größer als 0) | x
## param: vs | 0 = nachschüssig (Zahlung am Periodenende), 1 = vorschüssig (am Anfang) | 1
## beispiel: rentenendwert(200,0.03,18,x,1)
## hinweis: Ist n gesucht, sind nur ganze Raten möglich: Zeilen n aufgerundet und E bei n aufger.
Define LibPub rentenendwert(zzr,zzi,zzn,zze,zzvs)=Func
©rentenendwert(R,i,n,E,vs): Endwert einer Rente – gesuchte Größe = x
Local zzmo,zzu,zzneg,zzart,zzq,zza,zzb,zzc,zzd,zzs,zzg,zzp,zzm,zzrho,zzdd,zzc2,zzc3,zzc4,zzc5,zzj,zzlo,zzhi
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
If string(zze)="x" Then
zzu:=zzu+1
Else
If zze<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine der Größen R, i, n, E muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: R und E müssen größer als 0 sein"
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
zzb:=zzi
zzc:=zzn
zzd:=zze
If string(zze)="x" Then
If zzi=0 Then
zzd:=zzn*zzr
Else
zzq:=1+zzi
zzd:=zzr*(zzq^zzn-1)/(zzq-1)*zzq^zzvs
EndIf
ElseIf string(zzr)="x" Then
If zzi=0 Then
zza:=zze/zzn
Else
zzq:=1+zzi
zza:=zze*(zzq-1)/((zzq^zzn-1)*zzq^zzvs)
EndIf
ElseIf string(zzn)="x" Then
If zzi=0 Then
zzc:=zze/zzr
zzg:=ceiling(round(zzc,6))
zzp:=zzg*zzr
Else
zzq:=1+zzi
zzs:=zze*(zzq-1)/(zzr*zzq^zzvs)+1
If zzs<=0 Then
Return "Fehler: der Endwert E wird mit diesen Raten nie erreicht"
EndIf
zzc:=ln(zzs)/ln(zzq)
zzg:=ceiling(round(zzc,6))
zzp:=zzr*(zzq^zzg-1)/(zzq-1)*zzq^zzvs
EndIf
Return ["R",zza;"i",zzb;"n",zzc;"E",zzd;"Rentenart",zzart;"n aufgerundet",zzg;"E bei n aufger.",zzp]
Else
If fPart(zzn)/=0 Then
Return "Fehler: ist i gesucht, muss n eine ganze Zahl sein"
EndIf
zzm:=zzn+zzvs
zzrho:=zze/zzr+zzvs
If zzm=1 Then
Return "Fehler: bei n=1 nachschüssig ist E=R für jeden Zinssatz – i ist nicht bestimmt"
EndIf
If zzrho<=1 Then
Return "Fehler: kein Zinssatz größer als −100 % möglich (E ist zu klein im Vergleich zu R)"
EndIf
zzdd:=zzrho-zzm
If abs(zzdd)<=zzm*10^(0-3) Then
zzc2:=zzm*(zzm-1)/2
zzc3:=zzc2*(zzm-2)/3
zzc4:=zzc3*(zzm-3)/4
zzc5:=zzc4*(zzm-4)/5
zzb:=2*zzdd/(zzc2+sqrt(zzc2^2+4*zzc3*zzdd))
For zzj,1,2
zzb:=zzb-(zzb*(zzc2+zzb*(zzc3+zzb*(zzc4+zzb*zzc5)))-zzdd)/(zzc2+zzb*(2*zzc3+zzb*(3*zzc4+4*zzb*zzc5)))
EndFor
Else
If zzdd>0 Then
zzlo:=(zzrho/zzm)^(1/(zzm-1))
Else
zzlo:=1-1/zzrho
EndIf
zzhi:=(zzrho/zzm)^(2/(zzm-1))
zzs:=nSolve((yy1^zzm-1)/(yy1-1)=zzrho,yy1=(zzlo+zzhi)/2,zzlo,zzhi)
If getType(zzs)/="NUM" Then
Return "Fehler: i konnte nicht numerisch bestimmt werden"
EndIf
zzq:=zzs
If abs((zzq^zzm-1)/(zzq-1)-zzrho)>zzrho*10^(0-6) Then
Return "Fehler: i konnte nicht numerisch bestimmt werden"
EndIf
zzb:=zzq-1
EndIf
EndIf
Return ["R",zza;"i",zzb;"n",zzc;"E",zzd;"Rentenart",zzart]
EndFunc
