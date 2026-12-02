## name: konfintervall
## gruppe: 19
## syntax: konfintervall(xquer,σ,n,γ)
## kurz: Konfidenzintervall für μ bei bekanntem σ: xquer ± z·σ/√n
## param: xquer | Stichprobenmittelwert (x quer) | 50.3
## param: σ | bekannte Standardabweichung σ (größer als 0) | 2
## param: n | Stichprobenumfang (natürliche Zahl ≥ 1) | 16
## param: γ | Konfidenzniveau γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: konfintervall(50.3,2,16,0.95)
## hinweis: σ unbekannt (nur s aus der Stichprobe): konfintervallt bzw. konfintliste verwenden
Define LibPub konfintervall(zzxq,zzsig,zzn,zzga)=Func
©konfintervall(xquer,σ,n,γ): Konfidenzintervall xquer ± z·σ/√n (σ bekannt)
Local zzmo,zzal,zzz,zzh
zzmo:=setMode(5,2)
If zzsig<=0 Then
Return "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
EndIf
If zzn<1 or fPart(zzn)/=0 Then
Return "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 1 sein"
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
zzh:=zzz*zzsig/sqrt(zzn)
Return ["γ = 1-α",1-zzal;"α",zzal;"z(1-α/2)",zzz;"untere Grenze",zzxq-zzh;"obere Grenze",zzxq+zzh;"halbe Breite",zzh]
EndFunc
