## name: nominalzins
## gruppe: 21
## syntax: nominalzins(inom,m)
## kurz: Bankkonvention: Periodenzins inom/m und effektiver Jahreszins
## param: inom | nominaler Jahreszinssatz (0.15 = 15 % p. a.) | 0.15
## param: m | Zinsperioden pro Jahr (12 = monatlich, 4 = quartalsweise) | 4
## beispiel: nominalzins(0.15,4)
## hinweis: Nicht die übliche Lehrbuchformel! Konform (äquivalent) rechnet zinsumrechnung
Define LibPub nominalzins(zzin,zzm)=Func
©nominalzins(inom,m): relativer Periodenzins inom/m, effektiver Jahreszins
Local zzmo,zzp
zzmo:=setMode(5,2)
If zzm<=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
If fPart(zzm)/=0 Then
Return "Fehler: m muss eine positive ganze Zahl sein (z. B. 12 oder 4)"
EndIf
zzp:=zzin/zzm
If zzp<=0-1 Then
Return "Fehler: inom/m muss größer als −1 sein (Zinssatz als Dezimalzahl, 15 % = 0.15)"
EndIf
Return ["i nominal",zzin;"m",zzm;"Periodenzins i/m",zzp;"eff. Jahreszins",(1+zzp)^zzm-1]
EndFunc
