## name: internerzins
## gruppe: 22
## syntax: internerzins(A0,R)
## kurz: Interner Zinssatz: −A0+R1/(1+i)+…+Rn/(1+i)^n = 0 (Dezimalzahl)
## param: A0 | Anschaffungskosten | 80000
## param: R | Rückflüsse R1, R2, …, Rn der Jahre 1 bis n als Liste | {30000,35000,40000}
## beispiel: internerzins(80000,{30000,35000,40000})
## hinweis: Ergebnis als Dezimalzahl (0.14 = 14 %). Wechseln die Rt mehrmals das Vorzeichen, kann es mehrere Lösungen geben
Define LibPub internerzins(zza0,zzr)=Func
©internerzins(A0,R): interner Zinssatz (Kapitalwert C0 = 0)
Local zzmo,zzn,zzk,zzj,zzc,zzl,zzs,zzw,zzv,zzh
zzmo:=setMode(5,2)
If getType(zzr)="NUM" Then
Return "Fehler: die Rückflüsse R als Liste eingeben, z. B. {30000,35000,40000}"
EndIf
If zza0=0 Then
Return "Fehler: A0 darf nicht 0 sein"
EndIf
zzn:=dim(zzr)
zzk:=0
While zzk=0
If zzn=0 Then
zzk:=1
ElseIf zzr[zzn]/=0 Then
zzk:=1
Else
zzn:=zzn-1
EndIf
EndWhile
If zzn=0 Then
Return "Fehler: alle Rückflüsse sind 0 – kein interner Zinssatz"
EndIf
zzc:=0-zza0
For zzj,1,zzn
zzc:=zzc+zzr[zzj]*yy1^zzj
EndFor
zzl:=polyRoots(zzc,yy1)
zzw:=0
zzs:={0}
For zzj,1,dim(zzl)
If zzl[zzj]>0 Then
zzv:=1/zzl[zzj]-1
If zzw=0 Then
zzs:={zzv}
Else
zzs:=augment(zzs,{zzv})
EndIf
zzw:=zzw+1
EndIf
EndFor
If zzw=0 Then
Return "Fehler: kein interner Zinssatz – C0 ist für keinen Zinssatz über −100 % gleich 0"
EndIf
For zzj,1,zzw-1
For zzk,1,zzw-zzj
If zzs[zzk]>zzs[zzk+1] Then
zzh:=zzs[zzk]
zzs[zzk]:=zzs[zzk+1]
zzs[zzk+1]:=zzh
EndIf
EndFor
EndFor
zzl:={zzs[1]}
zzn:=1
For zzj,2,zzw
If zzs[zzj]-zzl[zzn]>10^(0-6)*max(1,abs(zzs[zzj])) Then
zzl:=augment(zzl,{zzs[zzj]})
zzn:=zzn+1
EndIf
EndFor
If zzn=1 Then
Return zzl[1]
EndIf
Return "Mehrere interne Zinssätze: "&string(zzl)&" (die Zahlungsreihe wechselt mehrmals das Vorzeichen)"
EndFunc
