## name: dgllinear
## gruppe: 17
## syntax: dgllinear(a,s,x,x0,y0)
## kurz: Lineare DGL y' + a·y = s(x) mit y(x0) = y0: yh, yp, C, Lösung
## param: a | konstanter Koeffizient a (eine Zahl) | 3
## param: s | Störfunktion s(x), z. B. 6*x (0 = homogen) | 6*x
## param: x | Variable | x
## param: x0 | Anfangsstelle | 0
## param: y0 | Anfangswert y(x0) | 1
## beispiel: dgllinear(3,6*x,x,0,1)
## hinweis: y = yh + yp; yh = C·e^(-a·x). yp = e^(-a·x)·∫s·e^(a·x)dx (eine partikuläre Lösung). Bogenmaß.
Define LibPub dgllinear(zza,zzs,zzv,zzx0,zzy0)=Func
©dgllinear(a,s,x,x0,y0): löst y'+a·y=s(x), y(x0)=y0
Local zzmo,zzq,zzi,zzyp,zzp0,zzc,zzt,zzh,zzg
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzq:=approx(zza)
If getType(zzq)/="NUM" Then
Return "Fehler: a muss eine Zahl sein (konstanter Koeffizient)"
EndIf
zzi:=integral(zzs*exp(zza*zzv),zzv)
zzt:=string(zzi)
If inString(zzt,"∫")>0 or inString(zzt,"integral")>0 Then
Return "Fehler: keine geschlossene Stammfunktion von s·e^(a·x) gefunden"
EndIf
zzyp:=expand(exp(0-zza*zzv)*zzi)
zzp0:=limit(zzyp,zzv,zzx0)
zzt:=string(zzp0)
If inString(zzt,"undef")>0 or inString(zzt,"∞")>0 Then
Return "Fehler: yp ist bei x0 nicht definiert"
EndIf
zzc:=(zzy0-zzp0)*exp(zza*zzx0)
zzq:=approx(zzc)
If getType(zzq)="NUM" Then
zzt:=string(zzc)
If inString(zzt,"sin")>0 or inString(zzt,"cos")>0 or inString(zzt,"tan")>0 Then
zzc:=zzq
EndIf
EndIf
If approx(zza)=0 Then
zzh:="C"
zzg:=string(yy3+zzyp)
Else
zzh:=string(yy3*exp(0-zza*zzv))
zzq:=inString(zzh,"yy3")
If zzq>0 Then
zzh:=(left(zzh,zzq-1))&"C"&(mid(zzh,zzq+3))
EndIf
zzg:=string(yy3*exp(0-zza*zzv)+zzyp)
EndIf
zzq:=inString(zzg,"yy3")
If zzq>0 Then
zzg:=(left(zzg,zzq-1))&"C"&(mid(zzg,zzq+3))
EndIf
Return ["yh (homogen)",zzh;"yp (partikulär)",zzyp;"y allgemein",zzg;"C",zzc;"Lösung y",(zzy0-zzp0)*exp(zza*zzx0)*exp(0-zza*zzv)+zzyp]
EndFunc
