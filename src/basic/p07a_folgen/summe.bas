## name: summe
## gruppe: 13
## syntax: summe(t,k,a,b)
## kurz: Summe der Terme t für k = a, a+1, …, b (Σ-Zeichen)
## param: t | Term in der Laufvariablen, z. B. 2^k | 2^k
## param: k | Laufvariable (Symbol ohne gespeicherten Wert) | k
## param: a | Startwert (ganze Zahl) | 0
## param: b | Endwert (ganze Zahl ≥ a, auch ∞ oder ein Symbol) | 63
## beispiel: summe(2^k,k,0,63)
## hinweis: Exakt, wenn t exakt ist. Mit Symbol als Endwert (z. B. n) erscheint eine Summenformel. Rechnet im Bogenmaß
Define LibPub summe(zzt,zzv,zza,zzb)=Func
©summe(t,k,a,b): Summe von t für k = a bis b
Local zzmo,zzh,zzw
zzmo:=setMode(2,1)
zzh:=approx(zza)
zzw:=approx(zzb)
If getType(zzh)="NUM" Then
If fPart(zzh)/=0 Then
Return "Fehler: der Startwert a muss eine ganze Zahl sein"
EndIf
EndIf
If getType(zzw)="NUM" Then
If abs(zzw)<10^99 Then
If fPart(zzw)/=0 Then
Return "Fehler: der Endwert b muss eine ganze Zahl sein"
EndIf
EndIf
If getType(zzh)="NUM" Then
If zzw<zzh Then
Return "Fehler: der Endwert b muss mindestens so groß wie der Startwert a sein"
EndIf
EndIf
EndIf
Return sumSeq(zzt,zzv,zza,zzb)
EndFunc
