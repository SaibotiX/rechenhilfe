## name: flaechezwischen
## gruppe: 16
## syntax: flaechezwischen(f,g,x,a,b)
## kurz: Fläche zwischen den Graphen von f und g von a bis b (Integral |f-g|)
## param: f | erster Funktionsterm, z. B. x+2 | x+2
## param: g | zweiter Funktionsterm, z. B. x^2 | x^2
## param: x | Variable | x
## param: a | linke Grenze (z. B. 1. Schnittstelle) | -1
## param: b | rechte Grenze (z. B. 2. Schnittstelle) | 2
## beispiel: flaechezwischen(x+2,x^2,x,-1,2)
## hinweis: Die Schnittstellen als Grenzen erhältst du mit nullstellen(f-g,x).
Define LibPub flaechezwischen(zzf,zzg,zzv,zza,zzb)=Func
©flaechezwischen(f,g,x,a,b): Fläche zwischen f und g = ∫|f-g| von a bis b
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
zzr:=integral(abs(zzf-zzg),zzv,zzlo,zzhi)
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
