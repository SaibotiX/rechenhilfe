## name: expfunktion2p
## gruppe: 29
## syntax: expfunktion2p(x1,y1,x2,y2)
## kurz: Exponentialfunktion y=a·q^x durch zwei Punkte: a, q, μ=ln(q), VD/HWZ
## param: x1 | x-Wert (z. B. Zeit) des 1. Punktes | 2
## param: y1 | y-Wert des 1. Punktes | 3.7
## param: x2 | x-Wert des 2. Punktes (nicht gleich x1) | 15
## param: y2 | y-Wert des 2. Punktes (gleiches Vorzeichen wie y1) | 12.5
## beispiel: expfunktion2p(2,3.7,15,12.5)
## hinweis: y=a·q^x=a·e^(μ·x); a ist der Wert bei x=0 (Anfangswert). μ<0 bedeutet Abnahme
Define LibPub expfunktion2p(zzx1,zzy1,zzx2,zzy2)=Func
©expfunktion2p(x1,y1,x2,y2): y=a·q^x durch 2 Punkte: a, q, μ, VD/HWZ
Local zzmo,zzm,zzq,zza
zzmo:=setMode(5,2)
If zzx1=zzx2 Then
Return "Fehler: x1 und x2 dürfen nicht gleich sein"
EndIf
If zzy1*zzy2<=0 Then
Return "Fehler: y1 und y2 müssen dasselbe Vorzeichen haben und dürfen nicht 0 sein"
EndIf
zzm:=ln(zzy2/zzy1)/(zzx2-zzx1)
zzq:=exp(zzm)
zza:=zzy1*exp(0-zzm*zzx1)
If zzm>0 Then
Return ["a",zza;"q",zzq;"μ=ln(q)",zzm;"Änderung p in %",(zzq-1)*100;"Verdopplungszeit",ln(2)/zzm]
ElseIf zzm<0 Then
Return ["a",zza;"q",zzq;"μ=ln(q)",zzm;"Änderung p in %",(zzq-1)*100;"Halbwertszeit",ln(2)/(0-zzm);"D=ln(10)/|μ|",ln(10)/(0-zzm)]
EndIf
Return ["a",zza;"q",zzq;"μ=ln(q)",zzm;"Änderung p in %",0]
EndFunc
