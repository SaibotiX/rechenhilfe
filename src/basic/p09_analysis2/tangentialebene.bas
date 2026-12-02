## name: tangentialebene
## gruppe: 27
## syntax: tangentialebene(g,x,y,x0,y0)
## kurz: Tangentialebene an g(x,y) im Punkt (x0|y0|g(x0,y0))
## param: g | Funktionsterm in x und y, z. B. -x^2-2*y^2+5 | -x^2-2*y^2+5
## param: x | 1. Variable | x
## param: y | 2. Variable | y
## param: x0 | x-Koordinate des Berührpunktes | -2
## param: y0 | y-Koordinate des Berührpunktes | -1
## beispiel: tangentialebene(-x^2-2*y^2+5,x,y,-2,-1)
## hinweis: z - z0 = gx·(x-x0) + gy·(y-y0); Ergebnis z = a·x+b·y+c. Rechnet im Bogenmaß.
Define LibPub tangentialebene(zzg,zzv1,zzv2,zzx0,zzy0)=Func
©tangentialebene(g,x,y,x0,y0): Tangentialebene z=... im Punkt (x0|y0)
Local zzmo,zzq,zzh,zza,zzb,zzz,zzs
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
zzz:=zzh|yy1=zzx0 and yy2=zzy0
zza:=zza|yy1=zzx0 and yy2=zzy0
zzb:=zzb|yy1=zzx0 and yy2=zzy0
zzs:=string(zzz)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: g ist im Punkt nicht definiert"
EndIf
zzs:=string(zza)&" "&string(zzb)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: gx oder gy ist im Punkt nicht definiert (keine Tangentialebene)"
EndIf
zzq:=approx(zzz)
If getType(zzq)="NUM" Then
zzs:=string(zzz)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 Then
zzz:=zzq
EndIf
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
Return ["z0 = g(x0|y0)",zzz;"gx(x0|y0)",zza;"gy(x0|y0)",zzb;"Ebene z =",expand(zzz+zza*(zzv1-zzx0)+zzb*(zzv2-zzy0))]
EndFunc
