## name: betriebsoptimum
## gruppe: 23
## syntax: betriebsoptimum(K,x)
## kurz: Betriebsoptimum xopt (Minimum von K(x)/x), langfr. Preisuntergrenze
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: betriebsoptimum(x^3-12*x^2+60*x+98,x)
## hinweis: PUG = Preisuntergrenze; langfristige PUG = Stückkosten im Betriebsoptimum (kostendeckender Preis). Dezimalwerte.
Define LibPub betriebsoptimum(zzk,zzv)=Func
©betriebsoptimum(K,x): xopt = Minimum von K(x)/x, langfristige Preisuntergrenze
Local zzmo,zzq,zzh,zzh1,zzh2,zzs,zzl,zzn,zzi,zzx,zzw,zzy,zzc,zzfd,zzxo,zzyo
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzh:=expand(zzk/zzv,zzv)
zzh1:=derivative(zzh,zzv)
zzs:=string(zzh1)
zzxo:="keines"
zzyo:="keine"
If zzs="0" or zzs="0." Then
zzxo:="keines: K/x konstant"
zzyo:=approx(zzh)
Else
zzh2:=derivative(zzh1,zzv)
zzl:=zeros(zzh1,zzv)
zzn:=dim(zzl)
zzc:=0
zzfd:=0
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>0 Then
zzc:=zzc+1
zzw:=approx(limit(zzh2,zzv,zzx))
If getType(zzw)="NUM" Then
If zzw>0 Then
zzy:=approx(limit(zzh,zzv,zzx))
If zzfd=0 Then
zzfd:=1
zzxo:=zzx
zzyo:=zzy
ElseIf zzy<zzyo Then
zzxo:=zzx
zzyo:=zzy
EndIf
EndIf
EndIf
EndIf
EndFor
If zzfd=0 and zzc=0 Then
zzw:=approx(limit(zzh1,zzv,1))
If getType(zzw)="NUM" Then
If zzw>0 Then
zzxo:="keines: K/x steigt"
zzy:=approx(limit(zzh,zzv,0,1))
If getType(zzy)="NUM" Then
If inString(string(zzy),"∞")=0 Then
zzyo:=zzy
EndIf
EndIf
ElseIf zzw<0 Then
zzxo:="keines: K/x fällt"
EndIf
EndIf
EndIf
EndIf
Return ["Betriebsoptimum",zzxo;"PUG langfristig",zzyo]
EndFunc
