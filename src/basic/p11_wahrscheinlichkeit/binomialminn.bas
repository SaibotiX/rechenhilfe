## name: binomialminn
## gruppe: 19
## syntax: binomialminn(p,Pmin)
## kurz: Kleinstes n mit P(X ≥ 1) = 1−(1−p)^n ≥ Pmin („mindestens einmal“)
## param: p | Erfolgswahrscheinlichkeit pro Versuch (größer als 0) | 0.3
## param: Pmin | gewünschte Mindestwahrscheinlichkeit, z. B. 0.95 | 0.95
## beispiel: binomialminn(0.3,0.95)
## hinweis: Typische Frage: Wie oft muss man mindestens versuchen, damit mit mindestens 95 % wenigstens ein Erfolg eintritt? Rechnung: n ≥ ln(1−Pmin)/ln(1−p), aufgerundet
Define LibPub binomialminn(zzp,zzpw)=Func
©binomialminn(p,Pmin): kleinstes n mit P(X≥1) = 1−(1−p)^n ≥ Pmin
Local zzmo,zzn,zzf
zzmo:=setMode(5,2)
If zzp<=0 or zzp>1 Then
Return "Fehler: p muss größer als 0 und höchstens 1 sein (z. B. 0.3 oder 30%)"
EndIf
If zzpw<=0 or zzpw>=1 Then
Return "Fehler: Pmin muss größer als 0 und kleiner als 1 sein (z. B. 0.95 oder 95%)"
EndIf
If zzp=1 Then
Return 1
EndIf
If zzp<10^(0-12) Then
Return "Fehler: p ist zu klein für die Rechengenauigkeit (p muss mindestens 10^-12 sein)"
EndIf
zzn:=ceiling(ln(1-zzpw)/ln(1-zzp))
If zzn<1 Then
zzn:=1
EndIf
zzf:=0
While zzn>1 and zzf=0
If 1-(1-zzp)^(zzn-1)>=zzpw Then
zzn:=zzn-1
Else
zzf:=1
EndIf
EndWhile
While 1-(1-zzp)^zzn<zzpw
zzn:=zzn+1
EndWhile
Return zzn
EndFunc
