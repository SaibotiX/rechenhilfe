## name: betriebsminimum
## gruppe: 23
## syntax: betriebsminimum(K,x)
## kurz: Betriebsminimum xmin (Minimum von Kv(x)/x), kurzfr. Preisuntergrenze
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: betriebsminimum(x^3-12*x^2+60*x+98,x)
## hinweis: PUG = Preisuntergrenze. Steigt Kv/x überall (z. B. quadratisches K), ist die kurzfr. PUG = Kv/x für x→0. Dezimalwerte.
Define LibPub betriebsminimum(zzk,zzv)=Func
©betriebsminimum(K,x): xmin = Minimum von Kv(x)/x, kurzfristige Preisuntergrenze
Local zzmo,zzq,zzf,zzh,zzh1,zzh2,zzs,zzl,zzn,zzi,zzx,zzw,zzy,zzc,zzfd,zzxm,zzym
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzf:=limit(zzk,zzv,0)
zzs:=string(zzf)
If inString(zzs,"undef")>0 or inString(zzs,"∞")>0 Then
Return "Fehler: K(0) ist nicht definiert – die Fixkosten F = K(0) fehlen"
EndIf
zzq:=approx(zzf)
If getType(zzq)/="NUM" Then
Return "Fehler: K(0) ist keine Zahl – K darf nur die Mengenvariable enthalten"
EndIf
zzh:=expand((zzk-zzf)/zzv,zzv)
zzh1:=derivative(zzh,zzv)
zzs:=string(zzh1)
zzxm:="keines"
zzym:="keine"
If zzs="0" or zzs="0." Then
zzxm:="keines: Kv/x konstant"
zzym:=approx(zzh)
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
zzxm:=zzx
zzym:=zzy
ElseIf zzy<zzym Then
zzxm:=zzx
zzym:=zzy
EndIf
EndIf
EndIf
EndIf
EndFor
If zzfd=0 and zzc=0 Then
zzw:=approx(limit(zzh1,zzv,1))
If getType(zzw)="NUM" Then
If zzw>0 Then
zzxm:="keines: Kv/x steigt"
zzy:=approx(limit(zzh,zzv,0,1))
If getType(zzy)="NUM" Then
If inString(string(zzy),"∞")=0 Then
zzym:=zzy
EndIf
EndIf
ElseIf zzw<0 Then
zzxm:="keines: Kv/x fällt"
EndIf
EndIf
EndIf
EndIf
Return ["Betriebsminimum",zzxm;"PUG kurzfristig",zzym]
EndFunc
