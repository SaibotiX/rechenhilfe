## name: tilgplanannu
## gruppe: 21
## syntax: tilgplanannu(K0,i,A)
## kurz: Tilgungsplan bei gegebener Annuität A bis zur Rückzahlung (Restrate)
## param: K0 | Kreditbetrag | 10000
## param: i | Zinssatz pro Periode (0.05 = 5 %) | 0.05
## param: A | Annuität pro Periode (größer als K0·i) | 3000
## beispiel: tilgplanannu(10000,0.05,3000)
## spalten: Jahr | Zinsen | Tilgung | Annuität | Restschuld
## hinweis: Ungerundet. Die letzte Zahlung ist kleiner (Restschuld + Zinsen). Höchstens 600 Zeilen
Define LibPub tilgplanannu(zzk0,zzi,zza)=Func
©tilgplanannu(K0,i,A): Tilgungsplan bei Annuität A Jahr|Zinsen|Tilgung|A|Rest
Local zzmo,zzk,zzz,zzt,zzm,zzj,zzc
zzmo:=setMode(5,2)
If zzk0<=0 Then
Return "Fehler: der Kreditbetrag K0 muss größer als 0 sein"
EndIf
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 5 % = 0.05)"
EndIf
If zza<=0 Then
Return "Fehler: die Annuität A muss größer als 0 sein"
EndIf
If zza<=zzk0*zzi Then
Return "Fehler: die Annuität A muss größer als die Zinsen K0·i sein (sonst wird nie getilgt)"
EndIf
If zzi=0 Then
zzc:=zzk0/zza
Else
zzc:=ln(zza/(zza-zzk0*zzi))/ln(1+zzi)
EndIf
If zzc>600 Then
Return "Fehler: mehr als 600 Zeilen nötig – größere Annuität A wählen"
EndIf
zzk:=zzk0
zzz:=zzk*zzi
If zzk+zzz<=zza+zza*10^(0-9) Then
zzt:=zzk
Else
zzt:=zza-zzz
EndIf
zzk:=zzk-zzt
zzm:=[1,zzz,zzt,zzz+zzt,zzk]
zzj:=1
While zzk>0
zzj:=zzj+1
If zzj>601 Then
Return "Fehler: mehr als 600 Zeilen nötig – größere Annuität A wählen"
EndIf
zzz:=zzk*zzi
If zzk+zzz<=zza+zza*10^(0-9) Then
zzt:=zzk
Else
zzt:=zza-zzz
EndIf
zzk:=zzk-zzt
zzm:=colAugment(zzm,[zzj,zzz,zzt,zzz+zzt,zzk])
EndWhile
Return zzm
EndFunc
