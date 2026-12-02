## name: gradientan
## gruppe: 27
## syntax: gradientan(g,x,y,x0,y0)
## kurz: Gradient {gx(x0|y0), gy(x0|y0)} von g(x,y) in einem Punkt
## param: g | Funktionsterm in x und y, z. B. x^2*y^3+3*x-y | x^2*y^3+3*x-y
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## param: x0 | x-Koordinate des Punktes | 2
## param: y0 | y-Koordinate des Punktes | 1
## beispiel: gradientan(x^2*y^3+3*x-y,x,y,2,1)
## hinweis: Rechnet im Bogenmaß. Ergebnis als Liste {gx, gy} im Punkt (x0|y0).
Define LibPub gradientan(zzg,zzv1,zzv2,zzx0,zzy0)=Func
©gradientan(g,x,y,x0,y0): Gradient {gx,gy} im Punkt (x0|y0)
Local zzmo,zzq,zzh,zza,zzb,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv1)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzq:=approx(zzv2)
If getType(zzq)="NUM" Then
Return "Fehler: y muss eine Variable ohne gespeicherten Wert sein"
EndIf
If string(zzv1)=string(zzv2) Then
Return "Fehler: x und y müssen zwei verschiedene Variablen sein"
EndIf
zzh:=limit(limit(zzg,zzv1,yy1),zzv2,yy2)
zza:=derivative(zzh,yy1)
zzb:=derivative(zzh,yy2)
zza:=zza|yy1=zzx0 and yy2=zzy0
zzb:=zzb|yy1=zzx0 and yy2=zzy0
zzs:=string(zza)&" "&string(zzb)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: gx oder gy ist im Punkt nicht definiert (g dort nicht differenzierbar)"
EndIf
zzq:=approx(zza)
If getType(zzq)="NUM" Then
zzs:=string(zza)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zza:=zzq
EndIf
EndIf
zzq:=approx(zzb)
If getType(zzq)="NUM" Then
zzs:=string(zzb)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzb:=zzq
EndIf
EndIf
Return {zza,zzb}
EndFunc
