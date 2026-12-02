## name: kest
## gruppe: 21
## syntax: kest(i,st)
## kurz: Zinssatz nach Kapitalertragsteuer: (1−st)·i, z. B. st = 0.25
## param: i | Zinssatz vor Steuer (0.04 = 4 %) | 0.04
## param: st | Steuersatz als Dezimalzahl (25 % = 0.25) | 0.25
## beispiel: kest(0.04,0.25)
## hinweis: Das Ergebnis peff wird dann statt i in zinseszins, rentenendwert usw. eingesetzt
Define LibPub kest(zzi,zzst)=Func
©kest(i,st): Zinssatz nach Steuer (1−st)·i, z. B. st=0.25
Local zzmo
zzmo:=setMode(5,2)
If zzst<0 Then
Return "Fehler: der Steuersatz st darf nicht negativ sein"
EndIf
If zzst>1 Then
Return "Fehler: st als Dezimalzahl eingeben (25 % = 0.25), höchstens 1"
EndIf
Return (1-zzst)*zzi
EndFunc
