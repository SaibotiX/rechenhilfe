## name: einheitsmatrix
## gruppe: 12
## syntax: einheitsmatrix(n)
## kurz: Einheitsmatrix E mit n Zeilen und n Spalten
## param: n | Anzahl der Zeilen (= Spalten), ganze Zahl ab 1 | 3
## beispiel: einheitsmatrix(3)
## hinweis: E hat 1 in der Hauptdiagonale und sonst 0; es gilt A·E = E·A = A.
Define LibPub einheitsmatrix(zzn)=Func
©einheitsmatrix(n): Einheitsmatrix E (n × n)
If getType(zzn)/="NUM" Then
Return "Fehler: n muss eine ganze Zahl ab 1 sein, z. B. 3"
EndIf
If zzn<1 Then
Return "Fehler: n muss eine ganze Zahl ab 1 sein, z. B. 3"
EndIf
If fPart(zzn)/=0 Then
Return "Fehler: n muss eine ganze Zahl ab 1 sein, z. B. 3"
EndIf
Return identity(exact(zzn))
EndFunc
