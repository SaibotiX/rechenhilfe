## name: dgltypb
## gruppe: 17
## syntax: dgltypb(μ,K,x,x0,y0)
## kurz: DGL Typ B: y' = μ·(y+K) mit y(x0) = y0; Lösung y = C·e^(μ·x) - K
## param: μ | Faktor μ | -0.05
## param: K | Konstante K (y' = a·y+b: μ = a, K = b/a) | 0
## param: x | Variable | t
## param: x0 | Anfangsstelle | 0
## param: y0 | Anfangswert y(x0) | 1.5
## beispiel: dgltypb(-0.05,0,t,0,1.5)
## hinweis: y' = a·y + b umschreiben: μ = a, K = b/a. Beispiel: S' = -0.02·S + 4 → μ = -0.02, K = -200.
Define LibPub dgltypb(zzmu,zzk,zzv,zzx0,zzy0)=Func
©dgltypb(μ,K,x,x0,y0): löst y'=μ·(y+K), y(x0)=y0
Local zzmo,zzq,zzc,zzs,zzt,zzlim
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: x muss eine Variable ohne gespeicherten Wert sein"
EndIf
zzc:=(zzy0+zzk)*exp(0-zzmu*zzx0)
zzs:=string(yy3*exp(zzmu*zzv)-zzk)
zzq:=approx(zzmu)
If getType(zzq)="NUM" Then
If zzq=0 Then
zzs:=string(yy3-zzk)
EndIf
EndIf
zzq:=inString(zzs,"yy3")
If zzq>0 Then
zzs:=(left(zzs,zzq-1))&"C"&(mid(zzs,zzq+3))
EndIf
zzq:=approx(zzmu)
zzt:=approx(zzc)
If getType(zzq)="NUM" Then
If zzq<0 Then
zzlim:=0-zzk
ElseIf zzq=0 Then
zzlim:=zzy0
ElseIf getType(zzt)="NUM" Then
If zzt>0 Then
zzlim:="+∞ (wächst unbeschränkt)"
ElseIf zzt<0 Then
zzlim:="-∞ (fällt unbeschränkt)"
Else
zzlim:=0-zzk
EndIf
Else
zzlim:="unbeschränkt (außer C = 0)"
EndIf
Else
zzlim:=string(0-zzk)&" (falls μ < 0)"
EndIf
Return ["y allgemein",zzs;"C",zzc;"Lösung y",zzc*exp(zzmu*zzv)-zzk;"Grenzwert x→∞",zzlim]
EndFunc
