## name: kredit
## gruppe: 21
## syntax: kredit(K0,i,n)
## kurz: Annuitätenkredit: Annuität A, Gesamtzahlung, Zinsen gesamt
## param: K0 | Kreditbetrag | 49000
## param: i | Zinssatz pro Periode (0.04 = 4 %) | 0.04
## param: n | Anzahl der Raten (ganze Zahl) | 4
## beispiel: kredit(49000,0.04,4)
## hinweis: Raten am Periodenende: A=K0·q^n·(q−1)/(q^n−1), q=1+i. Ganzer Plan: tilgungsplan
Define LibPub kredit(zzk0,zzi,zzn)=Func
©kredit(K0,i,n): Annuität A=K0·q^n·(q−1)/(q^n−1), Gesamtzahlung, Zinsen
Local zzmo,zzq,zza
zzmo:=setMode(5,2)
If zzk0<=0 Then
Return "Fehler: der Kreditbetrag K0 muss größer als 0 sein"
EndIf
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 4 % = 0.04)"
EndIf
If zzn<1 Then
Return "Fehler: n muss eine ganze Zahl ab 1 sein"
EndIf
If fPart(zzn)/=0 Then
Return "Fehler: n muss eine ganze Zahl ab 1 sein"
EndIf
If zzi=0 Then
zza:=zzk0/zzn
Else
zzq:=1+zzi
zza:=zzk0*zzq^zzn*(zzq-1)/(zzq^zzn-1)
EndIf
Return ["Annuität A",zza;"Gesamtzahlung",zzn*zza;"Zinsen gesamt",zzn*zza-zzk0]
EndFunc
