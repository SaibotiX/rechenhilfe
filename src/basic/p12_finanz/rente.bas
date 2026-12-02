## name: rente
## gruppe: 21
## syntax: rente(R,i,n)
## kurz: Rente: Endwert und Barwert, nachschüssig und vorschüssig
## param: R | Ratenhöhe | 1000
## param: i | Zinssatz pro Rentenperiode (0.03 = 3 %) | 0.03
## param: n | Anzahl der Raten | 10
## beispiel: rente(1000,0.03,10)
## hinweis: Voraussetzung Rentenperiode = Zinsperiode. Nachschüssig = Zahlung am Ende, vorschüssig = am Anfang
Define LibPub rente(zzr,zzi,zzn)=Func
©rente(R,i,n): Endwert/Barwert nachschüssig und vorschüssig
Local zzmo,zzq,zze,zzb
zzmo:=setMode(5,2)
If zzi<=0-1 Then
Return "Fehler: i muss größer als −1 sein (Zinssatz als Dezimalzahl, 3 % = 0.03)"
EndIf
If zzn<=0 Then
Return "Fehler: die Anzahl der Raten n muss größer als 0 sein"
EndIf
If zzi=0 Then
Return ["E nachschüssig",zzn*zzr;"B nachschüssig",zzn*zzr;"E vorschüssig",zzn*zzr;"B vorschüssig",zzn*zzr]
EndIf
zzq:=1+zzi
zze:=zzr*(zzq^zzn-1)/(zzq-1)
zzb:=zze*zzq^(0-zzn)
Return ["E nachschüssig",zze;"B nachschüssig",zzb;"E vorschüssig",zze*zzq;"B vorschüssig",zzb*zzq]
EndFunc
