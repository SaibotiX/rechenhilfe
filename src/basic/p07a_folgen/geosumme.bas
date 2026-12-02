## name: geosumme
## gruppe: 13
## syntax: geosumme(q,n)
## kurz: Geometrische Summe 1+q+q²+…+q^n = (q^(n+1)-1)/(q-1)
## param: q | Quotient q | 2
## param: n | höchster Exponent n (n+1 Summanden, ab 0) | 63
## beispiel: geosumme(2,63)
## hinweis: Achtung: Summe von k = 0 bis n, also n+1 Summanden (Form sn = b1+…+bn: georeihe). q = 1 ergibt n+1. n darf ein Symbol sein
Define LibPub geosumme(zzq,zzn)=Func
©geosumme(q,n): 1+q+q²+…+q^n = (q^(n+1)-1)/(q-1) (n+1 Summanden)
Local zzt
zzt:=approx(zzn)
If getType(zzt)="NUM" Then
If zzt<0 or fPart(zzt)/=0 Then
Return "Fehler: n muss eine natürliche Zahl ≥ 0 sein (höchster Exponent)"
EndIf
EndIf
zzt:=approx(zzq)
If getType(zzt)="NUM" Then
If zzt=1 Then
Return zzn+1
EndIf
EndIf
Return (zzq^(zzn+1)-1)/(zzq-1)
EndFunc
