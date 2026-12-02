## name: zinseszins
## gruppe: 21
## syntax: zinseszins(K0,i,n,Kn)
## kurz: Zinseszins Kn=K0·(1+i)^n – gesuchte Größe als x eingeben
## param: K0 | Anfangskapital | 2000
## param: i | Jahreszinssatz (0.06 = 6 %) | 0.06
## param: n | Laufzeit in Jahren | 6
## param: Kn | Endkapital | x
## beispiel: zinseszins(2000,0.06,6,x)
Define LibPub zinseszins(zzk0,zzi,zzn,zzkn)=Func
©zinseszins(K0,i,n,Kn): Zinseszins; gesuchte Größe = x
Local zzmo,zzu,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
If string(zzk0)="x" Then
zzu:=zzu+1
EndIf
If string(zzi)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzkn)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzk0
zzb:=zzi
zzc:=zzn
zzd:=zzkn
If string(zzkn)="x" Then
zzd:=zzk0*(1+zzi)^zzn
ElseIf string(zzk0)="x" Then
zza:=zzkn/((1+zzi)^zzn)
ElseIf string(zzi)="x" Then
zzb:=(zzkn/zzk0)^(1/zzn)-1
Else
zzc:=ln(zzkn/zzk0)/ln(1+zzi)
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd;"n aufgerundet",ceiling(zzc);"Kn dann",zza*(1+zzb)^ceiling(zzc)]
EndIf
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd]
EndFunc
