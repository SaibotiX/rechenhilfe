## name: mittelwertfkt
## gruppe: 16
## syntax: mittelwertfkt(f,x,a,b)
## kurz: Linearer Mittelwert m = 1/(b-a)·(Integral von f von a bis b)
## param: f | Funktionsterm, z. B. 20+5*exp(-x/10) | 20+5*exp(-x/10)
## param: x | Variable | x
## param: a | linke Grenze | 0
## param: b | rechte Grenze | 10
## beispiel: mittelwertfkt(20+5*exp(-x/10),x,0,10)
## hinweis: m ist die Höhe des Rechtecks über [a;b] mit derselben (orientierten) Fläche wie f. Winkel im Bogenmaß.
Define LibPub mittelwertfkt(zzf,zzv,zza,zzb)=Func
©mittelwertfkt(f,x,a,b): linearer Mittelwert 1/(b-a)·∫f von a bis b
Local zzmo,zzq,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zzb-zza)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return "Fehler: a und b müssen verschieden sein (Division durch b-a = 0)"
EndIf
EndIf
zzr:=integral(zzf,zzv,zza,zzb)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: das Integral existiert nicht (Polstelle oder Lücke zwischen a und b?)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: das Integral divergiert (Wert "&(zzs)&")"
EndIf
zzr:=zzr/(zzb-zza)
zzs:=string(zzr)
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
