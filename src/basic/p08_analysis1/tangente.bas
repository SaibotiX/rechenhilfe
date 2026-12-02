## name: tangente
## gruppe: 16
## syntax: tangente(f,x,x0)
## kurz: Tangente an f im Punkt (x0|f(x0)): y = k·x+d (Bogenmaß)
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable | x
## param: x0 | Stelle des Berührpunkts | -3/2
## beispiel: tangente(x^2-x-1,x,-3/2)
## hinweis: k = f'(x0), d = f(x0)-k·x0. Winkelfunktionen im Bogenmaß.
Define LibPub tangente(zzf,zzv,zzx0)=Func
©tangente(f,x,x0): Tangente an f im Punkt (x0|f(x0)), y = k·x+d
Local zzmo,zzq,zzy,zzk,zzd,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzy:=limit(zzf,zzv,zzx0)
zzs:=string(zzy)
If zzs="undef" or inString(zzs,"∞")>0 Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht definiert – keine Tangente"
EndIf
zzk:=limit(derivative(zzf,zzv),zzv,zzx0)
zzs:=string(zzk)
If zzs="undef" Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht differenzierbar (z. B. Knick) – keine Tangente"
EndIf
If inString(zzs,"∞")>0 Then
zzs:=string(zzy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy:=approx(zzy)
EndIf
Return ["x0",zzx0;"y0 = f(x0)",zzy;"Steigung k","unendlich (senkrecht)";"Abschnitt d","keiner";"Tangente",string(zzv)&" = "&string(zzx0)]
EndIf
zzs:=string(zzy)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzy:=approx(zzy)
EndIf
zzs:=string(zzk)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzk:=approx(zzk)
EndIf
zzd:=zzy-zzk*zzx0
Return ["x0",zzx0;"y0 = f(x0)",zzy;"Steigung k",zzk;"Abschnitt d",zzd;"Tangente: y =",zzk*zzv+zzd]
EndFunc
