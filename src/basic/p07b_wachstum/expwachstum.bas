## name: expwachstum
## gruppe: 15
## syntax: expwachstum(N0,λ,t,Nt)
## kurz: Exponentiell N(t)=N0·e^(λ·t) (λ<0: Abnahme), gesuchte Größe als x
## param: N0 | Bestand zur Zeit t=0 (größer als 0) | 2
## param: λ | Wachstumskonstante (auch μ genannt); bei Abnahme negativ eingeben | 0.25
## param: t | Zeit | 8
## param: Nt | Bestand N(t) zur Zeit t (größer als 0) | x
## beispiel: expwachstum(2,0.25,8,x)
## hinweis: Abnahme N0·e^(−λ·t) bzw. y0·e^(−μ·t): λ mit Minus eingeben, z. B. expwachstum(1000,-0.05,30,x)
Define LibPub expwachstum(zzn0,zzla,zzt,zznt)=Func
©expwachstum(N0,λ,t,Nt): N(t)=N0·e^(λ·t), λ<0 Abnahme – gesucht = x
Local zzmo,zzu,zzneg,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzn0)="x" Then
zzu:=zzu+1
Else
If zzn0<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzla)="x" Then
zzu:=zzu+1
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zznt)="x" Then
zzu:=zzu+1
Else
If zznt<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: N0 und N(t) müssen größer als 0 sein"
EndIf
zza:=zzn0
zzb:=zzla
zzc:=zzt
zzd:=zznt
If string(zznt)="x" Then
zzd:=zzn0*exp(zzla*zzt)
ElseIf string(zzn0)="x" Then
zza:=zznt*exp(0-zzla*zzt)
ElseIf string(zzla)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (λ ist dann nicht bestimmt)"
EndIf
zzb:=ln(zznt/zzn0)/zzt
Else
If zzla=0 Then
Return "Fehler: λ darf nicht 0 sein (der Bestand ändert sich dann nicht)"
EndIf
zzc:=ln(zznt/zzn0)/zzla
EndIf
If zzb>0 Then
Return ["N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"Faktor a=e^λ",exp(zzb);"Verdopplungszeit",ln(2)/zzb]
ElseIf zzb<0 Then
Return ["N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"Faktor a=e^λ",exp(zzb);"Halbwertszeit",ln(2)/(0-zzb)]
EndIf
Return ["N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"Faktor a=e^λ",exp(zzb)]
EndFunc
