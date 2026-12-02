## name: dgltypa
## gruppe: 17
## syntax: dgltypa(f,x,x0,y0)
## kurz: DGL Typ A: y' = f(x) mit y(x0) = y0 lösen (Stammfunktion + C)
## param: f | rechte Seite f(x), darf y nicht enthalten | 2*x^2-x+1
## param: x | Variable | x
## param: x0 | Anfangsstelle | 0
## param: y0 | Anfangswert y(x0) | -3
## beispiel: dgltypa(2*x^2-x+1,x,0,-3)
## hinweis: Ergebnis y(x) = F(x) - F(x0) + y0 mit einer Stammfunktion F von f. Rechnet im Bogenmaß.
Define LibPub dgltypa(zzf,zzv,zzx0,zzy0)=Func
©dgltypa(f,x,x0,y0): löst y'=f(x), y(x0)=y0
Local zzmo,zzq,zzs,zzff,zzc
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzff:=integral(zzf,zzv)
zzs:=string(zzff)
If inString(zzs,"∫")>0 or inString(zzs,"integral")>0 Then
Return "Fehler: keine geschlossene Stammfunktion von f gefunden"
EndIf
zzc:=limit(zzff,zzv,zzx0)
zzs:=string(zzc)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: die Stammfunktion ist bei x0 nicht definiert (f bei x0 nicht stetig?)"
EndIf
Return zzff-zzc+zzy0
EndFunc
