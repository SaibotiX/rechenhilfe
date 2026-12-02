## name: schwingung
## gruppe: 26
## syntax: schwingung(A,ω,φ0)
## kurz: Schwingung y=A·sin(ω·(x+φ0)): T, f, Verschiebung, Phase φ
## param: A | Amplitude (größer als 0) | 4
## param: ω | Kreisfrequenz (größer als 0) | 1/4
## param: φ0 | Nullphasenwinkel (Verschiebung nach links) | pi
## beispiel: schwingung(4,1/4,pi)
## hinweis: -φ0 = Nullstelle mit steigendem Graphen (Graph um φ0 nach links verschoben); φ = Winkel der Form sin(ω·t+φ)
Define LibPub schwingung(zzam,zzom,zzp0)=Func
©schwingung(A,ω,φ0): y=A·sin(ω·(x+φ0)) – T, f, Verschiebung, Phase
If approx(zzam)<=0 Then
Return "Fehler: A muss größer als 0 sein (es gilt -sin(u) = sin(u+π))"
EndIf
If approx(zzom)<=0 Then
Return "Fehler: ω muss größer als 0 sein"
EndIf
Return ["Amplitude A",zzam;"Kreisfrequenz ω",zzom;"Nullphase φ0",zzp0;"Periodendauer T",2*pi/zzom;"Frequenz f",zzom/(2*pi);"Verschiebung -φ0",0-zzp0;"Phase φ=ω·φ0",zzom*zzp0]
EndFunc
