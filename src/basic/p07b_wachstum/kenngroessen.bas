## name: kenngroessen
## gruppe: 29
## syntax: kenngroessen(art,w)
## kurz: Aus einer Kenngröße (μ, HWZ, VD, Lebensdauer, D, q) alle anderen
## param: art | Art des Wertes als Text: "mu", "hwz", "vd", "tau" (mittl. Lebensdauer), "d" oder "q" | "hwz"
## param: w | Wert der Kenngröße | 6
## beispiel: kenngroessen("hwz",6)
## hinweis: art in Anführungszeichen. μ ist die Rate in X0·e^(μ·t) bzw. y0·e^(−μ·t), hier immer positiv. VD und HWZ sind beide ln(2)/μ
Define LibPub kenngroessen(zzart,zzw)=Func
©kenngroessen(art,w): art = "mu","hwz","vd","tau","d" oder "q" – alle Kenngrößen
Local zzmo,zzmu
zzmo:=setMode(5,2)
If when(zzart="mu",1,0,2)=2 Then
Return "Fehler: art als Text in Anführungszeichen eingeben: mu, hwz, vd, tau, d oder q"
EndIf
zzmu:=0
If zzart="mu" or zzart="μ" or zzart="µ" or zzart="Mu" or zzart="MU" Then
If zzw=0 Then
Return "Fehler: μ darf nicht 0 sein"
EndIf
zzmu:=abs(zzw)
ElseIf zzart="q" or zzart="Q" Then
If zzw<=0 or zzw=1 Then
Return "Fehler: q muss größer als 0 und ungleich 1 sein"
EndIf
zzmu:=abs(ln(zzw))
ElseIf zzart="hwz" or zzart="HWZ" or zzart="Hwz" or zzart="vd" or zzart="VD" or zzart="Vd" Then
If zzw<=0 Then
Return "Fehler: die Zeit w muss größer als 0 sein"
EndIf
zzmu:=ln(2)/zzw
ElseIf zzart="tau" or zzart="Tau" or zzart="TAU" or zzart="mrt" or zzart="MRT" Then
If zzw<=0 Then
Return "Fehler: die Zeit w muss größer als 0 sein"
EndIf
zzmu:=1/zzw
ElseIf zzart="d" or zzart="D" Then
If zzw<=0 Then
Return "Fehler: die Zeit w muss größer als 0 sein"
EndIf
zzmu:=ln(10)/zzw
Else
Return "Fehler: unbekannte art (erlaubt: mu, hwz, vd, tau, d, q in Anführungszeichen)"
EndIf
Return ["μ (Rate > 0)",zzmu;"q Wachstum e^μ",exp(zzmu);"q Zerfall e^(-μ)",exp(0-zzmu);"VD bzw. HWZ",ln(2)/zzmu;"Lebensdauer 1/μ",1/zzmu;"D-Wert ln(10)/μ",ln(10)/zzmu]
EndFunc
