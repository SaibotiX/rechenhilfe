## name: sinusfkt
## gruppe: 8
## syntax: sinusfkt(A,ω,φ)
## kurz: Sinusfunktion y=A·sin(ω·t+φ): T=2·π/ω, f=1/T, t0=-φ/ω
## param: A | Amplitude (größer als 0) | 3
## param: ω | Kreisfrequenz (größer als 0) | 2
## param: φ | Nullphasenwinkel im Bogenmaß | pi/4
## beispiel: sinusfkt(3,2,pi/4)
## hinweis: φ im Bogenmaß (rad); t0 = -φ/ω ist eine Nullstelle mit steigendem Graphen, die nächsten im Abstand T
Define LibPub sinusfkt(zzam,zzom,zzph)=Func
©sinusfkt(A,ω,φ): y=A·sin(ω·t+φ) – T, f und Nullstelle t0
If approx(zzam)<=0 Then
Return "Fehler: A muss größer als 0 sein (es gilt -sin(u) = sin(u+π))"
EndIf
If approx(zzom)<=0 Then
Return "Fehler: ω muss größer als 0 sein"
EndIf
Return ["Amplitude A",zzam;"Kreisfrequenz ω",zzom;"Nullphase φ",zzph;"Periodendauer T",2*pi/zzom;"Frequenz f",zzom/(2*pi);"Nullstelle t0",(0-zzph)/zzom]
EndFunc
