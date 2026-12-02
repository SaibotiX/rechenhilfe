## name: flaeche
## gruppe: 16
## syntax: flaeche(f,x,a,b)
## kurz: Fläche zwischen Graph von f und x-Achse von a bis b (Integral |f|)
## param: f | Funktionsterm, z. B. x^2-4 | x^2-4
## param: x | Variable | x
## param: a | linke Grenze | 0
## param: b | rechte Grenze | 3
## beispiel: flaeche(x^2-4,x,0,3)
## hinweis: Teile unter der x-Achse zählen positiv (Betrag). Das orientierte Integral liefert bestintegral().
Define LibPub flaeche(zzf,zzv,zza,zzb)=Func
©flaeche(f,x,a,b): Fläche zwischen Graph und x-Achse = ∫|f| von a bis b
Local zzmo,zzq,zzp,zzlo,zzhi,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzq:=approx(zza)
zzp:=approx(zzb)
If getType(zzq)/="NUM" and inString(string(zza),"∞")=0 Then
Return "Fehler: die Grenzen a und b müssen Zahlen sein"
EndIf
If getType(zzp)/="NUM" and inString(string(zzb),"∞")=0 Then
Return "Fehler: die Grenzen a und b müssen Zahlen sein"
EndIf
zzlo:=zza
zzhi:=zzb
If zzq>zzp Then
zzlo:=zzb
zzhi:=zza
EndIf
zzr:=integral(abs(zzf),zzv,zzlo,zzhi)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: die Fläche existiert nicht (Polstelle oder Lücke zwischen a und b?)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: die Fläche ist unendlich groß"
EndIf
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
