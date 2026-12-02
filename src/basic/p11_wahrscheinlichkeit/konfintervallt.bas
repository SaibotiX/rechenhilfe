## name: konfintervallt
## gruppe: 19
## syntax: konfintervallt(xquer,s,n,γ)
## kurz: Konfidenzintervall für μ bei unbekanntem σ: xquer ± t·s/√n, f = n−1
## param: xquer | Stichprobenmittelwert (x quer) | 50.3
## param: s | Standardabweichung der Stichprobe s(n−1) (größer als 0) | 2
## param: n | Stichprobenumfang (natürliche Zahl ≥ 2) | 16
## param: γ | Konfidenzniveau γ = 1−α, z. B. 0.95 (ein Wert unter 0.5 gilt als α) | 0.95
## beispiel: konfintervallt(50.3,2,16,0.95)
## hinweis: s mit Teiler n−1 (eingebaut: sx bzw. stDevSamp). t = (1−α/2)-Quantil der t-Verteilung mit f = n−1 Freiheitsgraden
Define LibPub konfintervallt(zzxq,zzs,zzn,zzga)=Func
©konfintervallt(xquer,s,n,γ): Konfidenzintervall xquer ± t·s/√n (σ unbekannt)
Local zzmo,zzal,zzt,zzh
zzmo:=setMode(5,2)
If zzs<=0 Then
Return "Fehler: s muss größer als 0 sein"
EndIf
If zzn<2 or fPart(zzn)/=0 Then
Return "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 2 sein"
EndIf
If zzga<=0 or zzga>=1 Then
Return "Fehler: γ muss zwischen 0 und 1 liegen (z. B. 0.95 oder 95%)"
EndIf
If zzga<0.5 Then
zzal:=zzga
Else
zzal:=1-zzga
EndIf
zzt:=invt(1-zzal/2,zzn-1)
zzh:=zzt*zzs/sqrt(zzn)
Return ["γ = 1-α",1-zzal;"α",zzal;"f = n-1",zzn-1;"t(1-α/2)",zzt;"untere Grenze",zzxq-zzh;"obere Grenze",zzxq+zzh;"halbe Breite",zzh]
EndFunc
