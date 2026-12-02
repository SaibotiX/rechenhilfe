## name: binomialkoeff
## gruppe: 19
## syntax: binomialkoeff(n,k)
## kurz: Binomialkoeffizient (n über k) = n!/(k!·(n−k)!) (exakt)
## param: n | Anzahl aller Elemente (natürliche Zahl) | 45
## param: k | Anzahl der ausgewählten Elemente (0 ≤ k ≤ n) | 6
## beispiel: binomialkoeff(45,6)
## hinweis: (n über k) = Anzahl der Möglichkeiten, k von n Elementen ohne Reihenfolge auszuwählen (Lotto 6 aus 45). Eingebauter Befehl: nCr(n,k)
Define LibPub binomialkoeff(zzn,zzk)=Func
©binomialkoeff(n,k): Binomialkoeffizient (n über k) = n!/(k!·(n−k)!)
If zzn<0 or fPart(zzn)/=0 Then
Return "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, 3, …)"
EndIf
If zzk<0 or fPart(zzk)/=0 Then
Return "Fehler: k muss eine natürliche Zahl sein (0, 1, 2, 3, …)"
EndIf
If zzk>zzn Then
Return "Fehler: k darf nicht größer als n sein (zuerst n, dann k eingeben)"
EndIf
Return nCr(zzn,zzk)
EndFunc
