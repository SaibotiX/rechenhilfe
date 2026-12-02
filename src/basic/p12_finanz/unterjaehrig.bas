## name: unterjaehrig
## gruppe: 21
## syntax: unterjaehrig(K0,im,m,n,Kn)
## kurz: Unterjährig Kn=K0·(1+im)^(n·m) – m angeben, gesuchte Größe als x
## param: K0 | Anfangskapital (größer als 0) | 1000
## param: im | Zinssatz pro Zinsperiode (0.0025 = 0.25 % p. m.) | 0.0025
## param: m | Zinsperioden pro Jahr (12 = monatlich, 4 = quartalsweise) | 12
## param: n | Laufzeit in Jahren | 5
## param: Kn | Endkapital nach n Jahren (größer als 0) | x
## beispiel: unterjaehrig(1000,0.0025,12,5,x)
## hinweis: im aus einem Jahreszinssatz: konform mit zinsumrechnung, Bankkonvention i/m mit nominalzins
Define LibPub unterjaehrig(zzk0,zzim,zzm,zzn,zzkn)=Func
©unterjaehrig(K0,im,m,n,Kn): Kn=K0·(1+im)^(n·m) – gesucht = x
Local zzmo,zzu,zzneg,zza,zzb,zzc,zzd,zzg
zzmo:=setMode(5,2)
If string(zzm)="x" Then
Return "Fehler: m (Zinsperioden pro Jahr) muss eine Zahl sein, nicht x"
EndIf
If zzm<=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
If fPart(zzm)/=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
zzu:=0
zzneg:=0
If string(zzk0)="x" Then
zzu:=zzu+1
Else
If zzk0<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzim)="x" Then
zzu:=zzu+1
Else
If zzim<=0-1 Then
zzneg:=2
EndIf
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzkn)="x" Then
zzu:=zzu+1
Else
If zzkn<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine der Größen K0, im, n, Kn muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: K0 und Kn müssen größer als 0 sein"
EndIf
If zzneg=2 Then
Return "Fehler: im muss größer als −1 sein (Zinssatz als Dezimalzahl, 0.25 % = 0.0025)"
EndIf
zza:=zzk0
zzb:=zzim
zzc:=zzn
zzd:=zzkn
If string(zzkn)="x" Then
zzd:=zzk0*(1+zzim)^(zzn*zzm)
ElseIf string(zzk0)="x" Then
zza:=zzkn*(1+zzim)^(0-zzn*zzm)
ElseIf string(zzim)="x" Then
If zzn=0 Then
Return "Fehler: n darf nicht 0 sein, wenn im gesucht ist"
EndIf
zzb:=(zzkn/zzk0)^(1/(zzn*zzm))-1
Else
If zzim=0 Then
Return "Fehler: im darf nicht 0 sein, wenn n gesucht ist (ohne Zinsen ändert sich K nicht)"
EndIf
zzc:=ln(zzkn/zzk0)/(zzm*ln(1+zzim))
If zzc<0 Then
Return "Fehler: n wäre negativ – Kn und K0 passen nicht zu diesem Zinssatz"
EndIf
zzg:=ceiling(round(zzc*zzm,6))
Return ["K0",zza;"im",zzb;"m",zzm;"n",zzc;"Kn",zzd;"Perioden n·m",zzc*zzm;"i effektiv",(1+zzb)^zzm-1;"n·m aufgerundet",zzg;"Kn bei n·m aufg.",zza*(1+zzb)^zzg]
EndIf
Return ["K0",zza;"im",zzb;"m",zzm;"n",zzc;"Kn",zzd;"Perioden n·m",zzc*zzm;"i effektiv",(1+zzb)^zzm-1]
EndFunc
