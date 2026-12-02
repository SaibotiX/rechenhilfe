## name: istdgllsg
## gruppe: 30
## syntax: istdgllsg(r,x,y,lsg)
## kurz: Probe: löst y = lsg(x) die DGL y' = r(x,y)? (Einsetzen)
## param: r | rechte Seite r(x,y) der DGL y' = r(x,y) | x*y
## param: x | unabhängige Variable | x
## param: y | Symbol für die Funktion y in r | y
## param: lsg | deine Lösung y(x), darf Konstanten wie c enthalten | c*exp(x^2/2)
## beispiel: istdgllsg(x*y,x,y,c*exp(x^2/2))
## hinweis: DGL vorher nach y' auflösen: y'+a·y = s wird r = s-a·y. Rechnet im Bogenmaß.
Define LibPub istdgllsg(zzr,zzv,zzw,zzk)=Func
©istdgllsg(r,x,y,lsg): Probe - erfüllt y=lsg die DGL y'=r(x,y)?
Local zzmo,zzq,zzs,zzl,zzrs,zzd,zzj,zzn,zzva,zzvb,zzt,zzh,zzkk,zzpt,zzwv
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
zzs:=string(zzk)
If inString(zzs,"=")>0 Then
zzk:=right(zzk)
EndIf
If string(derivative(zzk,zzw))/="0" Then
Return "Fehler: die Lösung darf "&string(zzw)&" nicht enthalten (nur "&string(zzv)&" und Konstanten)"
EndIf
zzl:=derivative(zzk,zzv)
zzrs:=limit(zzr,zzw,zzk)
zzd:=zzl-zzrs
zzs:=string(zzd)
If zzs="0" or zzs="0." Then
Return "RICHTIG: Einsetzen ergibt y' = r(x,y) (Differenz 0)"
EndIf
zzs:=string(expand(zzd))
If zzs="0" or zzs="0." Then
Return "RICHTIG: Einsetzen ergibt y' = r(x,y) (Differenz 0)"
EndIf
zzs:=string(comDenom(zzd))
If zzs="0" or zzs="0." Then
Return "RICHTIG: Einsetzen ergibt y' = r(x,y) (Differenz 0)"
EndIf
zzmo:=setMode(4,2)
zzpt:={0.6183,1.3127,2.4129}
zzn:=0
For zzj,1,3
zzt:=seq(zzl,zzv,zzpt[zzj],zzpt[zzj])
zzva:=zzt[1]
zzt:=seq(zzrs,zzv,zzpt[zzj],zzpt[zzj])
zzvb:=zzt[1]
zzq:=approx(zzva)
zzh:=approx(zzvb)
zzt:=approx(abs(zzva)+abs(zzvb))
zzkk:=1
If getType(zzt)="NUM" Then
zzkk:=27
EndIf
While zzkk<=26
zzs:=char(96+zzkk)
If expr("getType("&(zzs)&")")="NONE" Then
zzr:=expr(zzs)
zzwv:=0.6183+0.1371*zzkk+0.0917*zzj
zzt:=seq(zzva,zzr,zzwv,zzwv)
zzva:=zzt[1]
zzt:=seq(zzvb,zzr,zzwv,zzwv)
zzvb:=zzt[1]
zzq:=approx(zzva)
zzh:=approx(zzvb)
EndIf
zzkk:=zzkk+1
If getType(zzq)="NUM" and getType(zzh)="NUM" Then
zzkk:=27
EndIf
EndWhile
If getType(zzq)="NUM" and getType(zzh)="NUM" Then
zzn:=zzn+1
zzt:=abs(zzq-zzh)
If zzt>10^(0-9)*(abs(zzq)+abs(zzh)) and zzt>10^(0-11) Then
Return "FALSCH: Einsetzen ergibt y' - r(x,y) = "&string(expand(zzd))&" (nicht 0)"
EndIf
EndIf
EndFor
If zzn=0 Then
Return "UNKLAR: nicht entscheidbar; y' - r(x,y) = "&string(expand(zzd))
EndIf
Return "RICHTIG: Zahlenprobe an "&string(zzn)&" Stellen: y' = r(x,y)"
EndFunc
