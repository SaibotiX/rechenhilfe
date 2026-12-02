## name: ableitungan
## gruppe: 14
## syntax: ableitungan(f,x,x0)
## kurz: Differenzialquotient f'(x0): Ableitung an der Stelle x0 (Bogenmaß)
## param: f | Funktionsterm, z. B. x^2-x-1 | x^2-x-1
## param: x | Variable | x
## param: x0 | Stelle | 2
## beispiel: ableitungan(x^2-x-1,x,2)
## hinweis: f'(x0) ist die Steigung der Tangente im Punkt (x0|f(x0)). Winkel im Bogenmaß.
Define LibPub ableitungan(zzf,zzv,zzx0)=Func
©ableitungan(f,x,x0): Ableitung f'(x0) an der Stelle x0 (Bogenmaß)
Local zzmo,zzq,zzy,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzy:=limit(zzf,zzv,zzx0)
zzs:=string(zzy)
If zzs="undef" or inString(zzs,"∞")>0 Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht definiert (Polstelle oder Sprung)"
EndIf
zzr:=limit(derivative(zzf,zzv),zzv,zzx0)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: f ist an der Stelle x0 = "&string(zzx0)&" nicht differenzierbar (z. B. Knick)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: f'(x0) existiert nicht – senkrechte Tangente bei x0 = "&string(zzx0)
EndIf
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
