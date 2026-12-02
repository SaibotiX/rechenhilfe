## name: zinseszins
## gruppe: 21
## syntax: zinseszins(K0,i,n,Kn)
## kurz: Zinseszins Kn=K0·(1+i)^n – gesuchte Größe als x eingeben
## param: K0 | Anfangskapital (Barwert, größer als 0) | 2000
## param: i | Jahreszinssatz (0.06 = 6 %) | 0.06
## param: n | Laufzeit in Jahren | 6
## param: Kn | Endkapital nach n Jahren (größer als 0) | x
## beispiel: zinseszins(2000,0.06,6,x)
## hinweis: Ist n gesucht, gilt nur eine ganze Zahl von Jahren: siehe Zeilen n aufgerundet und Kn bei n aufger.
Define LibPub zinseszins(zzk0,zzi,zzn,zzkn)=Func
©zinseszins(K0,i,n,Kn): Kn=K0·(1+i)^n – gesuchte Größe = x
Local zzmo,zzu,zzneg,zza,zzb,zzc,zzd,zzg
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzk0)="x" Then
zzu:=zzu+1
Else
If zzk0<=0 Then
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
EndIf
If string(zzkn)="x" Then
zzu:=zzu+1
Else
If zzkn<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: K0 und Kn müssen größer als 0 sein"
EndIf
If zzneg=2 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 6 % = 0.06)"
EndIf
zza:=zzk0
zzb:=zzi
zzc:=zzn
zzd:=zzkn
If string(zzkn)="x" Then
zzd:=zzk0*(1+zzi)^zzn
ElseIf string(zzk0)="x" Then
zza:=zzkn*(1+zzi)^(0-zzn)
ElseIf string(zzi)="x" Then
If zzn=0 Then
Return "Fehler: n darf nicht 0 sein, wenn i gesucht ist"
EndIf
zzb:=(zzkn/zzk0)^(1/zzn)-1
Else
If zzi=0 Then
Return "Fehler: i darf nicht 0 sein, wenn n gesucht ist (ohne Zinsen ändert sich K nicht)"
EndIf
zzc:=ln(zzkn/zzk0)/ln(1+zzi)
If zzc<0 Then
Return "Fehler: n wäre negativ – Kn und K0 passen nicht zu diesem Zinssatz"
EndIf
zzg:=ceiling(round(zzc,6))
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd;"q=1+i",1+zzb;"Faktor q^n",zzd/zza;"Zinsen Kn-K0",zzd-zza;"n aufgerundet",zzg;"Kn bei n aufger.",zza*(1+zzb)^zzg]
EndIf
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd;"q=1+i",1+zzb;"Faktor q^n",(1+zzb)^zzc;"Zinsen Kn-K0",zzd-zza]
EndFunc
