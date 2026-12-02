## name: logwachstum
## gruppe: 15
## syntax: logwachstum(S,N0,λ,t,Nt)
## kurz: Logistisch N(t)=S/(1+c·e^(−λ·t)), c=(S−N0)/N0; gesuchte Größe als x
## param: S | Sättigungswert (Kapazitätsgrenze, größer als 0) | 1000
## param: N0 | Bestand zur Zeit t=0 (größer als 0) | 50
## param: λ | Konstante λ (größer als 0) | 0.4
## param: t | Zeit | 6
## param: Nt | Bestand N(t) zur Zeit t (größer als 0) | x
## beispiel: logwachstum(1000,50,0.4,6,x)
## hinweis: Wendezeit tw=ln(c)/λ: dort ist N=S/2 und das Wachstum am stärksten. Form mit a: λ=−ln(a) eingeben
Define LibPub logwachstum(zzs,zzn0,zzla,zzt,zznt)=Func
©logwachstum(S,N0,λ,t,Nt): N(t)=S/(1+c·e^(−λ·t)) – gesucht = x
Local zzmo,zzu,zzneg,zzss,zza,zzb,zzc,zzd,zzcc,zzr,zze,zzh
zzmo:=setMode(5,2)
zzu:=0
zzneg:=0
If string(zzs)="x" Then
zzu:=zzu+1
Else
If zzs<=0 Then
zzneg:=1
EndIf
EndIf
If string(zzn0)="x" Then
zzu:=zzu+1
Else
If zzn0<=0 Then
zzneg:=1
EndIf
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
Else
If zznt<=0 Then
zzneg:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzneg=1 Then
Return "Fehler: S, N0, λ und N(t) müssen größer als 0 sein"
EndIf
zzss:=zzs
zza:=zzn0
zzb:=zzla
zzc:=zzt
zzd:=zznt
If string(zznt)="x" Then
zzh:=1+(zzs-zzn0)/zzn0*exp(0-zzla*zzt)
If zzh<=0 Then
Return "Fehler: für diese Werte gibt es keine Lösung"
EndIf
zzd:=zzs/zzh
ElseIf string(zzn0)="x" Then
zzh:=1+(zzs/zznt-1)*exp(zzla*zzt)
If zzh<=0 Then
Return "Fehler: keine Lösung (N0 wäre nicht größer als 0)"
EndIf
zza:=zzs/zzh
ElseIf string(zzs)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (S ist dann nicht bestimmt)"
EndIf
zze:=exp(0-zzla*zzt)
zzh:=zzn0-zznt*zze
If zzh=0 Then
Return "Fehler: keine Lösung (S wäre unendlich groß)"
EndIf
zzss:=zznt*zzn0*(1-zze)/zzh
If zzss<=0 Then
Return "Fehler: keine Lösung (S wäre nicht größer als 0)"
EndIf
Else
If zzs=zzn0 Then
Return "Fehler: S und N0 dürfen nicht gleich sein (der Bestand ist dann konstant)"
EndIf
zzr:=(zzs/zznt-1)/((zzs-zzn0)/zzn0)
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
zzcc:=(zzss-zza)/zza
If zzcc>0 Then
Return ["S",zzss;"N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"c",zzcc;"a=e^(-λ)",exp(0-zzb);"Wendezeit tw",ln(zzcc)/zzb;"N(tw)=S/2",zzss/2]
EndIf
Return ["S",zzss;"N0",zza;"λ",zzb;"t",zzc;"N(t)",zzd;"c",zzcc;"a=e^(-λ)",exp(0-zzb);"Wendezeit tw","keine (N0≥S)"]
EndFunc
