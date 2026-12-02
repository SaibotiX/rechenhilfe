## name: normale
## gruppe: 16
## syntax: normale(f,x,x0)
## kurz: Normale (senkrecht zur Tangente) an f im Punkt (x0|f(x0))
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable | x
## param: x0 | Stelle des Kurvenpunkts | -3/2
## beispiel: normale(x^2-x-1,x,-3/2)
## hinweis: Steigung der Normale k = -1/f'(x0); d = f(x0)-k·x0. Winkelfunktionen im Bogenmaß.
Define LibPub normale(zzf,zzv,zzx0)=Func
©normale(f,x,x0): Normale an f im Punkt (x0|f(x0)), y = k·x+d
Local zzmo,zzq,zzy,zzt,zzk,zzd,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzy:=limit(zzf,zzv,zzx0)
zzs:=string(zzy)
If zzs="undef" or inString(zzs,"∞")>0 Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht definiert – keine Normale"
EndIf
zzt:=limit(derivative(zzf,zzv),zzv,zzx0)
zzs:=string(zzt)
If zzs="undef" Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht differenzierbar (z. B. Knick) – keine Normale"
EndIf
zzs:=string(zzy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy:=approx(zzy)
EndIf
zzs:=string(zzt)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzt:=approx(zzt)
EndIf
zzs:=string(zzt)
If inString(zzs,"∞")>0 Then
Return ["x0",zzx0;"y0 = f(x0)",zzy;"f'(x0)","unendlich (senkrecht)";"Steigung k",0;"Abschnitt d",zzy;"Normale: y =",zzy]
EndIf
zzq:=approx(zzt)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return ["x0",zzx0;"y0 = f(x0)",zzy;"f'(x0)",zzt;"Steigung k","unendlich (senkrecht)";"Abschnitt d","keiner";"Normale",string(zzv)&" = "&string(zzx0)]
EndIf
EndIf
zzk:=(0-1)/zzt
zzd:=zzy-zzk*zzx0
Return ["x0",zzx0;"y0 = f(x0)",zzy;"f'(x0)",zzt;"Steigung k",zzk;"Abschnitt d",zzd;"Normale: y =",zzk*zzv+zzd]
EndFunc
