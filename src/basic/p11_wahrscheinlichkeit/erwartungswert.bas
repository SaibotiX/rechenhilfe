## name: erwartungswert
## gruppe: 19
## syntax: erwartungswert(xliste,pliste)
## kurz: Diskrete Zufallsvariable: Erwartungswert μ, Varianz σ², σ
## param: xliste | Werte x1, x2, …, xn der Zufallsvariablen X | {0,1,2,3}
## param: pliste | Wahrscheinlichkeiten P(X=xi), Summe muss 1 sein | {0.1,0.3,0.4,0.2}
## beispiel: erwartungswert({0,1,2,3},{0.1,0.3,0.4,0.2})
## hinweis: μ = Σ xi·P(X=xi), σ² = Σ (xi−μ)²·P(X=xi), σ = √σ². Brüche wie 1/6 genau eingeben (nicht 0.17)
Define LibPub erwartungswert(zzw,zzp)=Func
©erwartungswert(xliste,pliste): μ=E(X), σ²=V(X), σ (diskrete Zufallsvar.)
Local zzmo,zzn,zzv,zzi,zzs,zzmu,zzva
zzmo:=setMode(5,2)
If getType(zzw)="NUM" Then
Return "Fehler: die Werte müssen eine Liste sein, z. B. {0,1,2}"
EndIf
zzn:=dim(zzw)
If getType(zzn)/="NUM" Then
Return "Fehler: die Werte müssen eine Liste sein, z. B. {0,1,2}"
EndIf
If getType(zzp)="NUM" Then
Return "Fehler: die Wahrscheinlichkeiten müssen eine Liste sein, z. B. {0.2,0.5,0.3}"
EndIf
zzv:=dim(zzp)
If getType(zzv)/="NUM" Then
Return "Fehler: die Wahrscheinlichkeiten müssen eine Liste sein, z. B. {0.2,0.5,0.3}"
EndIf
If zzv/=zzn Then
Return "Fehler: Werteliste und Wahrscheinlichkeitsliste müssen gleich lang sein"
EndIf
For zzi,1,zzn
zzv:=approx(zzw[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Werte dürfen nur reelle Zahlen enthalten"
EndIf
zzv:=approx(zzp[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die Wahrscheinlichkeiten dürfen nur Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die Wahrscheinlichkeiten dürfen nur Zahlen enthalten"
EndIf
If zzv<0 or zzv>1 Then
Return "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
EndFor
zzs:=sum(zzp)
If abs(zzs-1)>10^(0-9) Then
Return "Fehler: die Summe der Wahrscheinlichkeiten ist "&string(zzs)&", sie muss 1 sein (Brüche wie 1/6 genau eingeben)"
EndIf
zzmu:=sum(zzw*zzp)
zzva:=sum((zzw-zzmu)^2*zzp)
Return ["Summe P(X=xi)",zzs;"μ = E(X)",zzmu;"σ² = V(X)",zzva;"σ = √V(X)",sqrt(zzva)]
EndFunc
