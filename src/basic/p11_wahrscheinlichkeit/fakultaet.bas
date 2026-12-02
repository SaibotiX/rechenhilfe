## name: fakultaet
## gruppe: 19
## syntax: fakultaet(n)
## kurz: Fakultät n! = n·(n−1)·…·1 mit 0! = 1 (exakt)
## param: n | natürliche Zahl (0, 1, 2, …) | 5
## beispiel: fakultaet(5)
## hinweis: Am Rechner geht auch direkt 5! (Zeichen ! über die Taste ?!▸)
Define LibPub fakultaet(zzn)=Func
©fakultaet(n): Fakultät n! = n·(n−1)·…·1, 0! = 1
If zzn<0 or fPart(zzn)/=0 Then
Return "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, 3, …)"
EndIf
Return zzn!
EndFunc
