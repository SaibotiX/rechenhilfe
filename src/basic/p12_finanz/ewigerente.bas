## name: ewigerente
## gruppe: 21
## syntax: ewigerente(R,i,B,vs)
## kurz: Ewige Rente B=R/i (vs=0) bzw. B=R·(1+i)/i (vs=1) – gesucht = x
## param: R | Rate pro Periode (größer als 0) | 3500
## param: i | Zinssatz pro Periode (größer als 0, 0.02 = 2 %) | 0.02
## param: B | Barwert (größer als 0) | x
## param: vs | 0 = nachschüssig (Zahlung am Periodenende), 1 = vorschüssig (am Anfang) | 0
## beispiel: ewigerente(3500,0.02,x,0)
## hinweis: Eine ewige Rente hat keinen Endwert. vorschüssig = nachschüssig + R
Define LibPub ewigerente(zzr,zzi,zzb,zzvs)=Func
©ewigerente(R,i,B,vs): ewige Rente B=R/i bzw. R·(1+i)/i – gesucht = x
Local zzmo,zzu,zzneg,zzart,zza,zzw,zzd
zzmo:=setMode(5,2)
If string(zzvs)="x" Then
Return "Fehler: vs muss 0 (nachschüssig) oder 1 (vorschüssig) sein"
EndIf
If zzvs/=0 and zzvs/=1 Then
Return "Fehler: vs muss 0 (nachschüssig) oder 1 (vorschüssig) sein"
EndIf
zzu:=0
zzneg:=0
If string(zzr)="x" Then
zzu:=zzu+1
Else
If zzr<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzi)="x" Then
zzu:=zzu+1
Else
If zzi<=0 Then
zzneg:=2
EndIf
EndIf
If string(zzb)="x" Then
zzu:=zzu+1
Else
If zzb<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine der Größen R, i, B muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: R und B müssen größer als 0 sein"
EndIf
If zzneg=2 Then
Return "Fehler: i muss größer als 0 sein (sonst gibt es keine ewige Rente)"
EndIf
If zzvs=1 Then
zzart:="vorschüssig"
Else
zzart:="nachschüssig"
EndIf
zza:=zzr
zzw:=zzi
zzd:=zzb
If string(zzb)="x" Then
zzd:=zzr*(1+zzi)^zzvs/zzi
ElseIf string(zzr)="x" Then
zza:=zzb*zzi/(1+zzi)^zzvs
ElseIf zzvs=0 Then
zzw:=zzr/zzb
Else
If zzb<=zzr Then
Return "Fehler: bei vorschüssig muss B größer als R sein"
EndIf
zzw:=zzr/(zzb-zzr)
EndIf
Return ["R",zza;"i",zzw;"B",zzd;"Rentenart",zzart]
EndFunc
