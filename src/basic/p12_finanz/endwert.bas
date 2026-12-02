## name: endwert
## gruppe: 21
## syntax: endwert(K,i,n)
## kurz: Endwert (aufzinsen): K·(1+i)^n
## param: K | heutiger Betrag (Barwert) | 5000
## param: i | Zinssatz pro Jahr (0.025 = 2.5 %) | 0.025
## param: n | Anzahl der Jahre | 8
## beispiel: endwert(5000,0.025,8)
## hinweis: Umkehrung (abzinsen): barwert. Mit x als gesuchter Größe: zinseszins
Define LibPub endwert(zzk,zzi,zzn)=Func
©endwert(K,i,n): Endwert K·(1+i)^n (aufzinsen)
Local zzmo
zzmo:=setMode(5,2)
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 2.5 % = 0.025)"
EndIf
Return zzk*(1+zzi)^zzn
EndFunc
