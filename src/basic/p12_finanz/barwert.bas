## name: barwert
## gruppe: 21
## syntax: barwert(K,i,n)
## kurz: Barwert (abzinsen): B=K·(1+i)^(−n)
## param: K | Betrag, der in n Jahren fällig ist | 35000
## param: i | Kalkulationszinssatz (0.045 = 4.5 %) | 0.045
## param: n | Anzahl der Jahre bis zur Zahlung | 3
## beispiel: barwert(35000,0.045,3)
## hinweis: Umkehrung (aufzinsen): endwert. Mehrere Zahlungen: barwertsumme
Define LibPub barwert(zzk,zzi,zzn)=Func
©barwert(K,i,n): Barwert B=K·(1+i)^(−n) (abzinsen)
Local zzmo
zzmo:=setMode(5,2)
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 4.5 % = 0.045)"
EndIf
Return zzk*(1+zzi)^(0-zzn)
EndFunc
