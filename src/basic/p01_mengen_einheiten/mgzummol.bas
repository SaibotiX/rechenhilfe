## name: mgzummol
## gruppe: 25
## syntax: mgzummol(c,M)
## kurz: Konzentration von mg/dL in mmol/L umrechnen (molare Masse M)
## param: c | Konzentration in mg/dL | 200
## param: M | molare Masse in g/mol (Cholesterin: 386) | 386
## beispiel: mgzummol(200,386)
## hinweis: Formel: c in mmol/L = c in mg/dL · 10 / M. Mit einem Buchstaben für c erscheint die Umrechnungsformel
Define LibPub mgzummol(zzc,zzmm)=Func
©mgzummol(c,M): mg/dL in mmol/L umrechnen: c·10/M (M in g/mol)
Local zzr
If getType(zzmm)="NUM" Then
If zzmm<=0 Then
Return "Fehler: die molare Masse M muss größer als 0 sein"
EndIf
EndIf
If getType(zzc)="NUM" Then
If zzc<0 Then
Return "Fehler: die Konzentration c darf nicht negativ sein"
EndIf
EndIf
zzr:=zzc*10/zzmm
If getType(zzr)="NUM" Then
If fPart(zzr)=0 Then
Return zzr
EndIf
EndIf
Return approx(zzr)
EndFunc
