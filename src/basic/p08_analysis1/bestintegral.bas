## name: bestintegral
## gruppe: 16
## syntax: bestintegral(f,x,a,b)
## kurz: Bestimmtes Integral von f von a bis b (orientierte Fläche)
## param: f | Funktionsterm, z. B. -x^4+2*x^3-x^2-3*x+2 | -x^4+2*x^3-x^2-3*x+2
## param: x | Integrationsvariable | x
## param: a | untere Grenze | -1
## param: b | obere Grenze | 1
## beispiel: bestintegral(-x^4+2*x^3-x^2-3*x+2,x,-1,1)
## hinweis: Flächen unter der x-Achse zählen negativ – für die Fläche: flaeche(). Winkel im Bogenmaß.
Define LibPub bestintegral(zzf,zzv,zza,zzb)=Func
©bestintegral(f,x,a,b): bestimmtes Integral von a bis b (Bogenmaß)
Local zzmo,zzq,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzr:=integral(zzf,zzv,zza,zzb)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: das Integral existiert nicht (Polstelle oder Lücke zwischen a und b?)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: das Integral divergiert (Wert "&(zzs)&")"
EndIf
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
