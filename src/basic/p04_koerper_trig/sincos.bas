## name: sincos
## gruppe: 26
## syntax: sincos(C1,C2,ω)
## kurz: C1·sin(ω·x)+C2·cos(ω·x) umformen in A·sin(ω·(x+φ0))
## param: C1 | Faktor vor dem Sinus | 3
## param: C2 | Faktor vor dem Cosinus | 4
## param: ω | Kreisfrequenz (größer als 0) | 2
## beispiel: sincos(3,4,2)
## hinweis: Winkel im Bogenmaß; die Phase φ = ω·φ0 liegt zwischen -π und π (Quadrant aus den Vorzeichen von C1 und C2)
Define LibPub sincos(zzc1,zzc2,zzom)=Func
©sincos(C1,C2,ω): C1·sin(ω·x)+C2·cos(ω·x) als A·sin(ω·(x+φ0))
Local zzmo,zzph,zzq,zzxa,zzya
zzmo:=setMode(2,1)
zzxa:=approx(zzc1)
zzya:=approx(zzc2)
If zzxa=0 and zzya=0 Then
Return "Fehler: C1 und C2 dürfen nicht beide 0 sein"
EndIf
If approx(zzom)<=0 Then
Return "Fehler: ω muss größer als 0 sein"
EndIf
If zzxa>0 Then
zzph:=arctan(zzc2/zzc1)
ElseIf zzxa<0 Then
If zzya>=0 Then
zzph:=arctan(zzc2/zzc1)+pi
Else
zzph:=arctan(zzc2/zzc1)-pi
EndIf
Else
If zzya>0 Then
zzph:=pi/2
Else
zzph:=0-pi/2
EndIf
EndIf
zzq:=zzph/pi
If getType(zzq)/="NUM" Then
zzph:=approx(zzph)
EndIf
Return ["Amplitude A",sqrt(zzc1^2+zzc2^2);"Phase φ=ω·φ0",zzph;"Nullphase φ0",zzph/zzom]
EndFunc
