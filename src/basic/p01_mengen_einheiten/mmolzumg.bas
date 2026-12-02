## name: mmolzumg
## gruppe: 25
## syntax: mmolzumg(c,M)
## kurz: Konzentration von mmol/L in mg/dL umrechnen (molare Masse M)
## param: c | Konzentration in mmol/L | 5
## param: M | molare Masse in g/mol (Cholesterin: 386) | 386
## beispiel: mmolzumg(5,386)
## hinweis: Formel: c in mg/dL = c in mmol/L · M / 10. Mit einem Buchstaben für c erscheint die Umrechnungsformel
Define LibPub mmolzumg(zzc,zzmm)=Func
©mmolzumg(c,M): mmol/L in mg/dL umrechnen: c·M/10 (M in g/mol)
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
zzr:=zzc*zzmm/10
If getType(zzr)="NUM" Then
If fPart(zzr)=0 Then
Return zzr
EndIf
EndIf
Return approx(zzr)
EndFunc
