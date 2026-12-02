## name: rotvolumeny
## gruppe: 16
## syntax: rotvolumeny(g,y,c,d)
## kurz: Rotation um die y-Achse: Vy = π·Integral von x² dy mit x = g(y)
## param: g | x als Funktion von y (Umkehrfunktion), z. B. sqrt(y) für y = x² | sqrt(y)
## param: y | Variable (y) | y
## param: c | untere Grenze (y-Wert) | 0
## param: d | obere Grenze (y-Wert) | 4
## beispiel: rotvolumeny(sqrt(y),y,0,4)
## hinweis: y = f(x) zuerst nach x auflösen: x = g(y). Die Grenzen c und d sind y-Werte!
Define LibPub rotvolumeny(zzg,zzv,zzc,zzd)=Func
©rotvolumeny(g,y,c,d): Rotation um die y-Achse, Vy = π·∫g(y)² dy von c bis d
Local zzmo,zzq,zzp,zzlo,zzhi,zzr,zzs
zzmo:=setMode(2,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. y angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzlo:=zzc
zzhi:=zzd
zzq:=approx(zzc)
zzp:=approx(zzd)
If getType(zzq)="NUM" Then
If getType(zzp)="NUM" Then
If zzq>zzp Then
zzlo:=zzd
zzhi:=zzc
EndIf
EndIf
EndIf
zzr:=pi*integral(zzg^2,zzv,zzlo,zzhi)
zzs:=string(zzr)
If zzs="undef" Then
Return "Fehler: das Volumen existiert nicht (Polstelle oder Lücke zwischen c und d?)"
EndIf
If inString(zzs,"∞")>0 Then
Return "Fehler: das Volumen ist unendlich groß"
EndIf
If inString(zzs,"sin")>0 or inString(zzs,"cos")>0 or inString(zzs,"tan")>0 or inString(zzs,"cot")>0 or inString(zzs,"sec")>0 or inString(zzs,"csc")>0 Then
zzr:=approx(zzr)
EndIf
Return zzr
EndFunc
