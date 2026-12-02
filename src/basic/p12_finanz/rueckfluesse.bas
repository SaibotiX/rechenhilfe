## name: rueckfluesse
## gruppe: 22
## syntax: rueckfluesse(E,A)
## kurz: Rückflüsse Rt = Et − At (Einnahmen minus Ausgaben je Jahr) als Liste
## param: E | Einnahmen E1, E2, … der Jahre 1 bis n als Liste | {50000,60000,70000}
## param: A | Ausgaben A1, A2, … der Jahre 1 bis n als Liste | {20000,25000,30000}
## beispiel: rueckfluesse({50000,60000,70000},{20000,25000,30000})
## hinweis: Die Anschaffungskosten A0 gehören nicht in die Liste A (sie werden in kapitalwert extra eingegeben)
Define LibPub rueckfluesse(zze,zza)=Func
©rueckfluesse(E,A): Liste der Rückflüsse Rt=Et−At
Local zzmo
zzmo:=setMode(5,2)
If getType(zze)="NUM" Then
Return "Fehler: E und A als Listen eingeben, z. B. {50000,60000} und {20000,25000}"
EndIf
If getType(zza)="NUM" Then
Return "Fehler: E und A als Listen eingeben, z. B. {50000,60000} und {20000,25000}"
EndIf
If dim(zze)/=dim(zza) Then
Return "Fehler: E und A müssen gleich viele Einträge haben"
EndIf
Return zze-zza
EndFunc
