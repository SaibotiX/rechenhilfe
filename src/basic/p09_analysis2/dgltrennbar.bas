## name: dgltrennbar
## gruppe: 17
## syntax: dgltrennbar(f,g,x,y,x0,y0)
## kurz: DGL y' = f(x)·g(y) mit y(x0) = y0 durch Trennung der Variablen
## param: f | Faktor f(x), nur mit x | x
## param: g | Faktor g(y), nur mit y | y
## param: x | unabhängige Variable | x
## param: y | Symbol für die gesuchte Funktion y | y
## param: x0 | Anfangsstelle | 0
## param: y0 | Anfangswert y(x0) | 2
## beispiel: dgltrennbar(x,y,x,y,0,2)
## hinweis: Rechnet ∫1/g(y)dy = ∫f(x)dx + C und löst nach y auf (falls möglich); intern exakt (0.2 → 1/5). Bogenmaß.
Define LibPub dgltrennbar(zzf,zzg,zzv,zzw,zzx0,zzy0)=Func
©dgltrennbar(f,g,x,y,x0,y0): löst y'=f(x)·g(y), y(x0)=y0
Local zzmo,zzq,zzs,zzt,zzg0,zzff,zzgg,zzc,zzimp,zzl,zzn,zzi,zzsol,zzd,zzsc
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzq:=approx(zzw)
If getType(zzq)="NUM" Then
Return "Fehler: y muss eine Variable ohne gespeicherten Wert sein"
EndIf
If string(zzv)=string(zzw) Then
Return "Fehler: x und y müssen zwei verschiedene Variablen sein"
EndIf
zzf:=exact(zzf)
zzg:=exact(zzg)
zzx0:=exact(zzx0)
zzy0:=exact(zzy0)
If string(derivative(zzf,zzw))/="0" Then
Return "Fehler: f darf nur von "&string(zzv)&" abhängen (nicht von "&string(zzw)&")"
EndIf
If string(derivative(zzg,zzv))/="0" Then
Return "Fehler: g darf nur von "&string(zzw)&" abhängen (nicht von "&string(zzv)&")"
EndIf
If string(derivative(zzg,zzw))="0" Then
zzq:=approx(zzg)
If getType(zzq)/="NUM" Then
Return "Fehler: g enthält "&string(zzw)&" nicht - Symbol für y prüfen (für y' = f(x) dgltypa verwenden)"
EndIf
EndIf
zzg0:=limit(zzg,zzw,zzy0)
zzs:=string(zzg0)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: g(y0) ist nicht definiert"
EndIf
zzq:=approx(zzg0)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return ["implizite Lösung","keine nötig: g(y0) = 0";"Lösung y",zzy0]
EndIf
EndIf
zzff:=integral(zzf,zzv)
zzgg:=integral(1/zzg,zzw)
zzt:=string(zzff)&" "&string(zzgg)
If inString(zzt,"∫")>0 or inString(zzt,"integral")>0 Then
Return "Fehler: keine geschlossene Stammfunktion von f oder 1/g gefunden"
EndIf
zzc:=limit(zzgg,zzw,zzy0)-limit(zzff,zzv,zzx0)
zzt:=string(zzc)
If inString(zzt,"undef")>0 or inString(zzt,"∞")>0 Then
Return "Fehler: Stammfunktion bei x0 oder y0 nicht definiert"
EndIf
zzimp:=string(zzgg)&" = "&string(zzff+zzc)
zzl:=zeros(zzgg-zzff-zzc,zzw)
zzsc:=approx(abs(zzy0))
If getType(zzsc)/="NUM" Then
zzsc:=0
EndIf
zzmo:=setMode(4,2)
zzn:=0
zzsol:=0
For zzi,1,dim(zzl)
zzt:=limit(zzl[zzi],zzv,zzx0)
zzd:=approx(zzt-zzy0)
If getType(zzd)="NUM" Then
If abs(zzd)<=10^(0-9)*(1+zzsc) Then
zzn:=zzn+1
zzsol:=zzl[zzi]
EndIf
ElseIf string(expand(zzt-zzy0))="0" Then
zzn:=zzn+1
zzsol:=zzl[zzi]
EndIf
EndFor
If zzn=0 Then
Return ["implizite Lösung",zzimp;"Lösung y","nicht explizit auflösbar (nur implizit)"]
EndIf
If zzn>1 Then
Return ["implizite Lösung",zzimp;"Lösung y","mehrere Äste passen zu y(x0) = y0"]
EndIf
Return ["implizite Lösung",zzimp;"Lösung y",zzsol]
EndFunc
