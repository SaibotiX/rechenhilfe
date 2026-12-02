## name: normalgl
## gruppe: 19
## syntax: normalgl(μ,σ,x1,p)
## kurz: P(X ≤ x1) = p nach μ, σ, x1 oder p lösen – gesuchte Größe als x
## param: μ | Erwartungswert μ | 100
## param: σ | Standardabweichung σ (größer als 0) | x
## param: x1 | Grenze x1 | 110
## param: p | Wahrscheinlichkeit P(X ≤ x1), zwischen 0 und 1 | 0.9
## beispiel: normalgl(100,x,110,0.9)
## hinweis: Rechnung über z = (x1−μ)/σ mit phi(z) = p. Für P(X ≥ x1) = q als p den Wert 1−q eingeben
Define LibPub normalgl(zzmu,zzsig,zzx,zzp)=Func
©normalgl(μ,σ,x1,p): P(X ≤ x1) = p lösen, gesuchte Größe = x
Local zzmo,zzu,zzbs,zzbp,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
zzbs:=0
zzbp:=0
If string(zzmu)="x" Then
zzu:=zzu+1
EndIf
If string(zzsig)="x" Then
zzu:=zzu+1
Else
If zzsig<=0 Then
zzbs:=1
EndIf
EndIf
If string(zzx)="x" Then
zzu:=zzu+1
EndIf
If string(zzp)="x" Then
zzu:=zzu+1
Else
If zzp<=0 or zzp>=1 Then
zzbp:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzbs=1 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzbp=1 Then
Return "Fehler: p muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"
EndIf
zza:=zzmu
zzb:=zzsig
zzc:=zzx
zzd:=zzp
If string(zzp)="x" Then
zzd:=normCdf(0-10^99,zzx,zzmu,zzsig)
ElseIf string(zzx)="x" Then
zzc:=invNorm(zzp,zzmu,zzsig)
ElseIf string(zzmu)="x" Then
zza:=zzx-invNorm(zzp)*zzsig
Else
If zzp=0.5 Then
Return "Fehler: bei p = 0.5 ist x1 = μ, σ ist dadurch nicht bestimmt"
EndIf
zzb:=(zzx-zzmu)/invNorm(zzp)
If zzb<=0 Then
Return "Fehler: kein σ > 0 möglich (für p > 0.5 muss x1 > μ sein, für p < 0.5 muss x1 < μ sein)"
EndIf
EndIf
Return ["μ",zza;"σ",zzb;"x1",zzc;"p = P(X≤x1)",zzd;"z = (x1-μ)/σ",(zzc-zza)/zzb]
EndFunc
