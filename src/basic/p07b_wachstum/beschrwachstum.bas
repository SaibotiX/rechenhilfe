## name: beschrwachstum
## gruppe: 15
## syntax: beschrwachstum(S,N0,λ,t,Nt)
## kurz: Beschränkt N(t)=S−(S−N0)·e^(−λ·t), gesuchte Größe als x
## param: S | Sättigungswert (Kapazitätsgrenze) | 100
## param: N0 | Bestand zur Zeit t=0 | 20
## param: λ | Konstante λ (größer als 0) | 0.2
## param: t | Zeit | 5
## param: Nt | Bestand N(t) zur Zeit t | x
## beispiel: beschrwachstum(100,20,0.2,5,x)
## hinweis: Gilt für Wachstum (N0<S) und Abnahme (N0>S, b=|S−N0|). Form mit a: λ=−ln(a) eingeben, z. B. -ln(0.8)
Define LibPub beschrwachstum(zzs,zzn0,zzla,zzt,zznt)=Func
©beschrwachstum(S,N0,λ,t,Nt): N(t)=S−(S−N0)·e^(−λ·t) – gesucht = x
Local zzmo,zzu,zzneg,zzss,zza,zzb,zzc,zzd,zzr,zze
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzs)="x" Then
zzu:=zzu+1
EndIf
If string(zzn0)="x" Then
zzu:=zzu+1
EndIf
If string(zzla)="x" Then
zzu:=zzu+1
Else
If zzla<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zznt)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: λ muss größer als 0 sein (Formel mit e^(−λ·t))"
EndIf
zzss:=zzs
zza:=zzn0
zzb:=zzla
zzc:=zzt
zzd:=zznt
If string(zznt)="x" Then
zzd:=zzs-(zzs-zzn0)*exp(0-zzla*zzt)
ElseIf string(zzn0)="x" Then
zza:=zzs-(zzs-zznt)*exp(zzla*zzt)
ElseIf string(zzs)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (S ist dann nicht bestimmt)"
EndIf
zze:=exp(0-zzla*zzt)
zzss:=(zznt-zzn0*zze)/(1-zze)
Else
If zzs=zzn0 Then
Return "Fehler: S und N0 dürfen nicht gleich sein (der Bestand ist dann konstant)"
EndIf
zzr:=(zzs-zznt)/(zzs-zzn0)
If zzr<=0 Then
Return "Fehler: N(t) muss zwischen N0 und S liegen (wird sonst nie erreicht)"
EndIf
If string(zzla)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (λ ist dann nicht bestimmt)"
EndIf
zzb:=(0-ln(zzr))/zzt
If zzb<=0 Then
Return "Fehler: N(t) muss zwischen N0 und S liegen (sonst wäre λ nicht größer als 0)"
EndIf
Else
zzc:=(0-ln(zzr))/zzla
EndIf
EndIf
Return ["S",zzss;"N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"b=|S-N0|",abs(zzss-zza);"a=e^(-λ)",exp(0-zzb)]
EndFunc
