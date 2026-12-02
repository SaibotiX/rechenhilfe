## name: binomisch
## gruppe: 3
## syntax: binomisch(a,b,n)
## kurz: Binomischer Lehrsatz: (a+b)^n ausmultipliziert
## param: a | Erster Summand, z. B. 2*x | 2*x
## param: b | Zweiter Summand (für a-b negativ eingeben) | 3
## param: n | Hochzahl (natürliche Zahl, höchstens 30) | 2
## beispiel: binomisch(2*x,3,2)
## hinweis: Für (a-b)^n den zweiten Summanden negativ eingeben, z. B. binomisch(x,-2,4).
Define LibPub binomisch(zza,zzb,zzn)=Func
©binomisch(a,b,n): (a+b)^n ausmultipliziert (n = 0, 1, 2, ... bis 30)
Local zzk
zzk:=approx(zzn)
If getType(zzk)/="NUM" Then
Return "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, ...)"
EndIf
If zzk<0 or fPart(zzk)/=0 Then
Return "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, ...)"
EndIf
If zzk>30 Then
Return "Fehler: n darf höchstens 30 sein"
EndIf
Return expand((zza+zzb)^exact(zzn))
EndFunc
