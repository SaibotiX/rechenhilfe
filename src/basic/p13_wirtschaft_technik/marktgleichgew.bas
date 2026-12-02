## name: marktgleichgew
## gruppe: 23
## syntax: marktgleichgew(pA,pN,x)
## kurz: Marktgleichgewicht pA(x) = pN(x): Gleichgewichtsmenge und -preis
## param: pA | Preisfunktion des Angebots pA(x), z. B. 2*x+40 | 2*x+40
## param: pN | Preisfunktion der Nachfrage pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: marktgleichgew(2*x+40,120-6*x,x)
## hinweis: Gesucht wird x ≥ 0 mit pA(x) = pN(x) und Preis ≥ 0. Dezimalwerte.
Define LibPub marktgleichgew(zzpa,zzpn,zzv)=Func
©marktgleichgew(pA,pN,x): Marktgleichgewicht pA(x)=pN(x): Menge, Preis
Local zzmo,zzq,zzd,zzs,zzl,zzn,zzi,zzj,zzx,zzy,zzc,zzr,zzrp,zzt
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zzd:=zzpa-zzpn
zzs:=string(zzd)
If zzs="0" or zzs="0." Then
Return "Fehler: pA und pN sind gleich – jede Menge wäre ein Gleichgewicht"
EndIf
zzl:=zeros(zzd,zzv)
zzn:=dim(zzl)
zzc:=0
zzr:={0}
zzrp:={0}
For zzi,1,zzn
zzx:=approx(zzl[zzi])
If getType(zzx)/="NUM" Then
Return "Fehler: Stellen nicht als Zahlen bestimmbar (weitere Variablen im Term oder unendlich viele Lösungen)"
EndIf
If zzx>=0 Then
zzy:=approx(limit(zzpn,zzv,zzx))
If getType(zzy)="NUM" Then
If zzy>=0 Then
zzc:=zzc+1
If zzc=1 Then
zzr:={zzx}
zzrp:={zzy}
Else
zzr:=augment(zzr,{zzx})
zzrp:=augment(zzrp,{zzy})
EndIf
EndIf
EndIf
EndIf
EndFor
If zzc=0 Then
Return "Kein Marktgleichgewicht: pA(x) = pN(x) hat keine Lösung mit x ≥ 0 und Preis ≥ 0"
EndIf
If zzc>1 Then
For zzi,1,zzc-1
For zzj,1,zzc-zzi
If zzr[zzj]>zzr[zzj+1] Then
zzt:=zzr[zzj]
zzr[zzj]:=zzr[zzj+1]
zzr[zzj+1]:=zzt
zzt:=zzrp[zzj]
zzrp[zzj]:=zzrp[zzj+1]
zzrp[zzj+1]:=zzt
EndIf
EndFor
EndFor
Return "Mehrere Marktgleichgewichte: Mengen x = "&string(zzr)&", Preise p = "&string(zzrp)
EndIf
Return ["Gleichgew.-Menge",zzr[1];"Gleichgew.-Preis",zzrp[1]]
EndFunc
