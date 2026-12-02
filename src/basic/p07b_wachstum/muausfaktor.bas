## name: muausfaktor
## gruppe: 29
## syntax: muausfaktor(F,t)
## kurz: Änderung um den Faktor F in der Zeit t: Rate μ, VD bzw. HWZ, D
## param: F | Faktor (8 = Verachtfachung, 10^(-6) = Abnahme um 6 Zehnerpotenzen) | 8
## param: t | Zeit, in der sich der Bestand um den Faktor F ändert | 21
## beispiel: muausfaktor(8,21)
## hinweis: F>1 Wachstum X0·e^(μ·t), F<1 Abnahme y0·e^(−μ·t); μ wird positiv angegeben, die Zeile sagt welche Form
Define LibPub muausfaktor(zzf,zzt)=Func
©muausfaktor(F,t): Faktor F in der Zeit t – Rate μ, VD bzw. HWZ, D
Local zzmo,zzm
zzmo:=setMode(5,2)
If zzf<=0 Then
Return "Fehler: der Faktor F muss größer als 0 sein"
EndIf
If zzf=1 Then
Return "Fehler: F=1 bedeutet keine Änderung (keine Rate bestimmbar)"
EndIf
If zzt<=0 Then
Return "Fehler: die Zeit t muss größer als 0 sein"
EndIf
zzm:=ln(zzf)/zzt
If zzm>0 Then
Return ["μ in e^(μ·t)",zzm;"Verdopplungszeit",ln(2)/zzm;"q je Zeiteinheit",exp(zzm)]
EndIf
Return ["μ in e^(-μ·t)",0-zzm;"Halbwertszeit",ln(2)/(0-zzm);"Lebensdauer 1/μ",1/(0-zzm);"D-Wert ln(10)/μ",ln(10)/(0-zzm);"q je Zeiteinheit",exp(zzm)]
EndFunc
