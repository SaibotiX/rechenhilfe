## name: kostenanalyse
## gruppe: 23
## syntax: kostenanalyse(K,x)
## kurz: Kostenfunktion K(x): F, Kv, K', Stückkosten, Optimum, Minimum, Kehre
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: kostenanalyse(x^3-12*x^2+60*x+98,x)
## hinweis: PUG = Preisuntergrenze (langfristig: Stückkosten im Betriebsoptimum, kurzfristig: var. Stückkosten im Betriebsminimum). Stellen als Dezimalzahlen.
Define LibPub kostenanalyse(zzk,zzv)=Func
©kostenanalyse(K,x): Fixkosten, Kv, K', Stückkosten, xopt, xmin, Kostenkehre
Local zzmo,zzq,zzf,zzkv,zzk1,zzk2,zzg,zzgv,zzh,zzh1,zzh2,zzs,zzl,zzn,zzi,zzj,zzx,zzw,zzy,zzc,zzfd,zzxo,zzyo,zzxm,zzym,zzr,zzt,zzkk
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
zzkv:=expand(zzk-zzf,zzv)
zzk1:=derivative(zzk,zzv)
zzk2:=derivative(zzk,zzv,2)
zzg:=expand(zzk/zzv,zzv)
zzgv:=expand((zzk-zzf)/zzv,zzv)
zzh:=zzg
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
zzh:=zzgv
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
zzs:=string(zzk2)
If zzs="0" or zzs="0." Then
zzkk:="keine (K linear)"
Else
zzl:=zeros(zzk2,zzv)
zzn:=dim(zzl)
zzc:=0
zzr:={0}
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>=0 Then
zzc:=zzc+1
If zzc=1 Then
zzr:={zzx}
Else
zzr:=augment(zzr,{zzx})
EndIf
EndIf
EndFor
If zzc=0 Then
zzkk:="keine (K'' ≠ 0)"
ElseIf zzc=1 Then
zzkk:=zzr[1]
Else
For zzi,1,zzc-1
For zzj,1,zzc-zzi
If zzr[zzj]>zzr[zzj+1] Then
zzt:=zzr[zzj]
zzr[zzj]:=zzr[zzj+1]
zzr[zzj+1]:=zzt
EndIf
EndFor
EndFor
zzkk:=string(zzr)
EndIf
EndIf
Return ["Fixkosten F",zzf;"var. Kosten Kv",zzkv;"Grenzkosten K'",zzk1;"Stückkosten K/x",zzg;"var. Stückkosten",zzgv;"Betriebsoptimum",zzxo;"PUG langfristig",zzyo;"Betriebsminimum",zzxm;"PUG kurzfristig",zzym;"Kostenkehre",zzkk]
EndFunc
