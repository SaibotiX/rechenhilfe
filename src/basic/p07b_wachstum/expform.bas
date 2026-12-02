## name: expform
## gruppe: 29
## syntax: expform(q)
## kurz: Faktor q pro Zeiteinheit umrechnen: Prozent, μ=ln(q), λ=log2(q), lg(q)
## param: q | Faktor pro Zeiteinheit in a·q^t (größer als 0) | 1.135
## beispiel: expform(1.135)
## hinweis: a·q^t = a·e^(μ·t) = a·2^(λ·t) = a·10^(lg(q)·t); Verdopplungs-/Halbwertszeit in der Zeiteinheit von t
Define LibPub expform(zzq)=Func
©expform(q): q umrechnen in Prozent, μ=ln(q), λ=log2(q), lg(q), VD/HWZ
Local zzmo,zzl
zzmo:=setMode(5,2)
If zzq<=0 Then
Return "Fehler: q muss größer als 0 sein"
EndIf
zzl:=ln(zzq)
If zzq>1 Then
Return ["Faktor q",zzq;"Änderung p in %",(zzq-1)*100;"μ=ln(q)",zzl;"λ=log2(q)",log(zzq,2);"lg(q)",log(zzq,10);"Verdopplungszeit",ln(2)/zzl]
ElseIf zzq<1 Then
Return ["Faktor q",zzq;"Änderung p in %",(zzq-1)*100;"μ=ln(q)",zzl;"λ=log2(q)",log(zzq,2);"lg(q)",log(zzq,10);"Halbwertszeit",ln(2)/(0-zzl)]
EndIf
Return ["Faktor q",zzq;"Änderung p in %",0;"μ=ln(q)",0;"λ=log2(q)",0;"lg(q)",0]
EndFunc
