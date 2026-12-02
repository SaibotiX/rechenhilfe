## name: gewinnanalyse
## gruppe: 23
## syntax: gewinnanalyse(K,p,x)
## kurz: Gewinn G=p·x-K: Gewinngrenzen, Gewinnmaximum, Cournot-Punkt
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: p | Preis: Zahl (fester Preis) oder Preisfunktion pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: gewinnanalyse(x^3-12*x^2+60*x+98,120-6*x,x)
## hinweis: xu = untere Gewinngrenze (Break-even-Point), xo = obere Gewinngrenze; Gewinnzone [xu; xo]. Cournot-Punkt nur bei Preisfunktion pN(x). Dezimalwerte.
Define LibPub gewinnanalyse(zzk,zzp,zzv)=Func
©gewinnanalyse(K,p,x): Gewinngrenzen, Gewinnmaximum, Cournot-Punkt
Local zzmo,zzq,zzg,zzg1,zzg2,zzs,zzl,zzn,zzi,zzj,zzx,zzw,zzy,zzc,zzr,zzt,zzxu,zzxo,zzfd,zzxm,zzym,zzxc,zzpc,zzh,zzu,zzgl,zzgr
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzg:=expand(zzp*zzv-zzk,zzv)
zzs:=string(zzg)
If zzs="0" or zzs="0." Then
Return "Fehler: G(x) = 0 für alle x (Erlös und Kosten sind gleich)"
EndIf
zzg1:=derivative(zzg,zzv)
zzg2:=derivative(zzg,zzv,2)
zzl:=zeros(zzg,zzv)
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
For zzi,1,zzc-1
For zzj,1,zzc-zzi
If zzr[zzj]>zzr[zzj+1] Then
zzt:=zzr[zzj]
zzr[zzj]:=zzr[zzj+1]
zzr[zzj+1]:=zzt
EndIf
EndFor
EndFor
zzxu:="keine"
zzxo:="keine"
If zzc=1 Then
zzw:=approx(limit(zzg1,zzv,zzr[1]))
If getType(zzw)="NUM" Then
If zzw>0 Then
zzxu:=zzr[1]
ElseIf zzw<0 Then
zzxo:=zzr[1]
Else
zzxu:=zzr[1]
zzxo:=zzr[1]
EndIf
EndIf
ElseIf zzc>=2 Then
For zzi,1,zzc
zzx:=zzr[zzi]
zzh:=10^(0-5)*max(1,abs(zzx))
zzu:=approx(seq(zzg,zzv,zzx-zzh,zzx+1.5*zzh,zzh))
zzgl:=zzu[1]
zzgr:=zzu[3]
If getType(zzxu)/="NUM" and getType(zzgr)="NUM" Then
If zzgr>0 Then
zzxu:=zzx
EndIf
EndIf
If zzx>0 and getType(zzgl)="NUM" Then
If zzgl>0 Then
zzxo:=zzx
EndIf
EndIf
EndFor
If getType(zzxu)/="NUM" and getType(zzxo)/="NUM" Then
zzxu:=zzr[1]
zzxo:=zzr[zzc]
EndIf
EndIf
zzxm:="keine"
zzym:="keiner"
zzs:=string(zzg1)
If zzs/="0" and zzs/="0." Then
zzl:=zeros(zzg1,zzv)
zzn:=dim(zzl)
zzfd:=0
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>0 Then
zzw:=approx(limit(zzg2,zzv,zzx))
If getType(zzw)="NUM" Then
If zzw<0 Then
zzy:=approx(limit(zzg,zzv,zzx))
If zzfd=0 Then
zzfd:=1
zzxm:=zzx
zzym:=zzy
ElseIf zzy>zzym Then
zzxm:=zzx
zzym:=zzy
EndIf
EndIf
EndIf
EndIf
EndFor
If zzfd=1 Then
zzy:=approx(limit(zzg,zzv,0))
If getType(zzy)="NUM" Then
If zzy>zzym Then
zzxm:=0
zzym:=zzy
EndIf
EndIf
EndIf
EndIf
zzs:=string(derivative(zzp,zzv))
If zzs="0" or zzs="0." Then
zzxc:="entfällt: p fest"
zzpc:="entfällt: p fest"
ElseIf getType(zzxm)="NUM" Then
zzxc:=zzxm
zzpc:=approx(limit(zzp,zzv,zzxm))
Else
zzxc:="keiner"
zzpc:="keiner"
EndIf
Return ["Gewinn G(x)",zzg;"Gewinngrenze xu",zzxu;"Gewinngrenze xo",zzxo;"gewinnmax. Menge",zzxm;"max. Gewinn",zzym;"Cournot-Menge xC",zzxc;"Cournot-Preis pC",zzpc;"Grenzgewinn G'",zzg1]
EndFunc
