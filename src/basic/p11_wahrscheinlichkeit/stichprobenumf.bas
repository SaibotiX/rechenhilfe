## name: stichprobenumf
## gruppe: 19
## syntax: stichprobenumf(σ,b,γ)
## kurz: Nötiger Stichprobenumfang n ≥ (z·σ/b)² für die halbe Breite b
## param: σ | bekannte Standardabweichung σ (größer als 0) | 2
## param: b | gewünschte halbe Breite des Konfidenzintervalls (größer als 0) | 0.5
## param: γ | Konfidenzniveau γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: stichprobenumf(2,0.5,0.95)
## hinweis: Ergebnis ist aufgerundet: das kleinste n, für das z·σ/√n ≤ b gilt
Define LibPub stichprobenumf(zzsig,zzbr,zzga)=Func
©stichprobenumf(σ,b,γ): nötiges n ≥ (z·σ/b)² für die halbe Breite b
Local zzmo,zzal,zzz
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzbr<=0 Then
Return "Fehler: die halbe Breite b muss größer als 0 sein"
EndIf
If zzga<=0 or zzga>=1 Then
Return "Fehler: γ muss zwischen 0 und 1 liegen (z. B. 0.95 oder 95%)"
EndIf
If zzga<0.5 Then
zzal:=zzga
Else
zzal:=1-zzga
EndIf
zzz:=invNorm(1-zzal/2)
Return ceiling((zzz*zzsig/zzbr)^2)
EndFunc
