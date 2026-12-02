## name: zahlenmenge
## gruppe: 1
## syntax: zahlenmenge(z)
## kurz: Kleinste Zahlenmenge (N, Z, Q, R oder C), in der die Zahl z liegt
## param: z | Zahl, exakt eingegeben, z. B. 3/4 oder sqrt(2) oder pi | 3/4
## beispiel: zahlenmenge(3/4)
## hinweis: Wurzeln, pi und Brüche exakt eingeben (Berechnungsmodus Auto). Eine Dezimalzahl wird so beurteilt, wie sie dasteht
Define LibPub zahlenmenge(zzz)=Func
©zahlenmenge(z): kleinste Zahlenmenge N, Z, Q, R oder C, in der z liegt
Local zzw,zzre,zzim,zzm,zzq,zzd
zzw:=approx(zzz)
zzre:=real(zzw)
zzim:=imag(zzw)
If getType(zzre)/="NUM" Then
Return "Fehler: z muss eine Zahl sein (keine Variable)"
EndIf
If getType(zzim)/="NUM" Then
Return "Fehler: z muss eine Zahl sein (keine Variable)"
EndIf
If zzim/=0 Then
Return "C: komplexe Zahl (nicht reell, liegt nicht in R)"
EndIf
If getType(zzz)/="NUM" Then
If abs(zzre)<10^4 Then
If zzre=0 Then
Return "UNKLAR: Term nicht exakt vereinfacht (Zahlenwert etwa 0). Vermutlich rational - bitte Term vereinfachen"
EndIf
For zzq,1,100
zzd:=zzre*zzq
If round(zzd,0)/=0 and abs(zzd-round(zzd,0))<10^(0-9) Then
Return "UNKLAR: Term nicht exakt vereinfacht (Zahlenwert etwa "&string(zzre)&"). Vermutlich rational - bitte Term vereinfachen"
EndIf
EndFor
EndIf
Return "R: irrationale Zahl (liegt auch in C, aber nicht in Q)"
EndIf
If fPart(zzz)=0 Then
If zzz>=0 Then
Return "N: natürliche Zahl (liegt auch in Z, Q, R und C)"
EndIf
Return "Z: ganze Zahl (liegt auch in Q, R und C, aber nicht in N)"
EndIf
If inString(string(zzz),".")=0 Then
Return "Q: rationale Zahl (liegt auch in R und C, aber nicht in Z)"
EndIf
zzm:=abs(zzz)
While zzm>=10
zzm:=zzm/10
EndWhile
While zzm<1
zzm:=zzm*10
EndWhile
If round(zzm,9)=zzm Then
Return "Q: rationale Zahl, endliche Dezimalzahl (liegt auch in R und C, aber nicht in Z)"
EndIf
Return "UNKLAR: gerundete Dezimalzahl. Bitte exakt eingeben (1/3, sqrt(2), pi) und Berechnungsmodus Auto wählen"
EndFunc
